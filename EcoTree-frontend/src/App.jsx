import { useEffect, useState } from "react";
import AppLayout from "./components/AppLayout.jsx";
import BrandLockup from "./components/BrandLockup.jsx";
import LoadingState from "./components/ui/LoadingState.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Goals from "./pages/Goals.jsx";
import Introduction from "./pages/Introduction.jsx";
import Login from "./pages/Login.jsx";
import Profile from "./pages/Profile.jsx";
import Register from "./pages/Register.jsx";
import Transactions from "./pages/Transactions.jsx";
import Tree from "./pages/Tree.jsx";
import Tips from "./pages/Tips.jsx";
import VerifyEmail from "./pages/VerifyEmail.jsx";
import { clearToken, getCurrentUser, getToken } from "./services/api.js";

const pages = {
  dashboard: Dashboard,
  tree: Tree,
  transactions: Transactions,
  goals: Goals,
  tips: Tips,
  profile: Profile
};

function getPageFromPath() {
  return window.location.pathname === "/dicas" ? "tips" : "dashboard";
}

export default function App() {
  const [token, setToken] = useState(() => getToken());
  const [currentUser, setCurrentUser] = useState(null);
  const [userLoading, setUserLoading] = useState(() => Boolean(getToken()));
  const [activePage, setActivePage] = useState(getPageFromPath);
  const [authPage, setAuthPage] = useState(
    () => window.location.pathname === "/verificar-email" ? "verify" : "login"
  );
  const [pendingEmail, setPendingEmail] = useState(
    () => sessionStorage.getItem("pendingVerificationEmail") || ""
  );
  const [showIntroduction, setShowIntroduction] = useState(false);

  useEffect(() => {
    function handleLogout() {
      clearToken();
      setToken(null);
      setCurrentUser(null);
      setUserLoading(false);
      setActivePage("dashboard");
      setAuthPage("login");
      setShowIntroduction(false);
    }

    window.addEventListener("auth:logout", handleLogout);
    return () => window.removeEventListener("auth:logout", handleLogout);
  }, []);

  useEffect(() => {
    function handlePopState() {
      setAuthPage(
        window.location.pathname === "/verificar-email" ? "verify" : "login"
      );
      setActivePage(getPageFromPath());
    }
    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);

  function showAuthPage(page) {
    const path = page === "verify" ? "/verificar-email" : "/";
    window.history.pushState({}, "", path);
    setAuthPage(page);
  }

  useEffect(() => {
    let active = true;

    async function loadCurrentUser() {
      if (!token) {
        setCurrentUser(null);
        setUserLoading(false);
        return;
      }

      setUserLoading(true);

      try {
        const data = await getCurrentUser();

        if (active) {
          setCurrentUser(data.usuario || data.user || data);
        }
      } catch {
        if (active) {
          setCurrentUser(null);
        }
      } finally {
        if (active) {
          setUserLoading(false);
        }
      }
    }

    loadCurrentUser();

    return () => {
      active = false;
    };
  }, [token]);

  function handleLogin() {
    window.history.replaceState({}, "", "/");
    setToken(getToken());
    setActivePage("dashboard");
    setAuthPage("login");
    setShowIntroduction(true);
  }

  function handleLogout() {
    clearToken();
    setToken(null);
    setCurrentUser(null);
    setUserLoading(false);
    setActivePage("dashboard");
    setAuthPage("login");
    setShowIntroduction(false);
  }

  function handleNavigate(page) {
    const nextPath = page === "tips" ? "/dicas" : "/";

    if (window.location.pathname !== nextPath) {
      window.history.pushState({}, "", nextPath);
    }

    setActivePage(page);
  }

  if (!token) {
    if (authPage === "verify") {
      return (
        <VerifyEmail
          initialEmail={pendingEmail}
          onVerified={(email) => {
            sessionStorage.removeItem("pendingVerificationEmail");
            setPendingEmail(email);
            showAuthPage("login");
          }}
          onShowLogin={() => showAuthPage("login")}
        />
      );
    }

    if (authPage === "register") {
      return (
        <Register
          onShowLogin={() => showAuthPage("login")}
          onVerificationRequired={(email) => {
            sessionStorage.setItem("pendingVerificationEmail", email);
            setPendingEmail(email);
            showAuthPage("verify");
          }}
        />
      );
    }

    return (
      <Login
        onLogin={handleLogin}
        onShowRegister={() => showAuthPage("register")}
        initialEmail={pendingEmail}
        onVerifyEmail={(email) => {
          sessionStorage.setItem("pendingVerificationEmail", email);
          setPendingEmail(email);
          showAuthPage("verify");
        }}
      />
    );
  }

  if (userLoading) {
    return (
      <main className="session-loading-screen">
        <BrandLockup className="session-loading-brand" />
        <LoadingState>Validando sua sessão...</LoadingState>
      </main>
    );
  }

  if (showIntroduction) {
    return (
      <Introduction
        profile={currentUser}
        onFinish={() => setShowIntroduction(false)}
      />
    );
  }

  const ActivePage = pages[activePage] || Dashboard;

  return (
    <AppLayout
      activePage={activePage}
      profile={currentUser}
      onNavigate={handleNavigate}
      onLogout={handleLogout}
    >
      <div className="page-transition" key={activePage}>
        <ActivePage
          currentUser={currentUser}
          onNavigate={handleNavigate}
          onLogout={handleLogout}
        />
      </div>
    </AppLayout>
  );
}

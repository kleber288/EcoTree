import { useEffect, useRef, useState } from "react";
import BrandLockup from "../components/BrandLockup.jsx";
import saplingIllustration from "../assets/introduction/sapling.svg";
import seedIllustration from "../assets/introduction/seed.svg";
import sproutIllustration from "../assets/introduction/sprout.svg";

const introCards = [
  {
    id: "tree",
    badge: "A",
    tone: "green",
    title: "Acompanhe sua árvore",
    text: "Visualize níveis, pontos e o próximo estágio da evolução."
  },
  {
    id: "records",
    badge: "R",
    tone: "amber",
    title: "Registre suas ações",
    text: "Organize entradas, saídas e hábitos sustentáveis."
  },
  {
    id: "goals",
    badge: "M",
    tone: "blue",
    title: "Crie metas possíveis",
    text: "Defina objetivos claros e acompanhe o progresso."
  },
  {
    id: "profile",
    badge: "P",
    tone: "violet",
    title: "Cuide do seu perfil",
    text: "Personalize sua foto e veja suas conquistas."
  }
];

const growthStages = [
  { id: "seed", label: "Semente", level: "Nível 1", image: seedIllustration },
  { id: "sprout", label: "Broto", level: "Nível 2", image: sproutIllustration },
  { id: "sapling", label: "Muda", level: "Nível 3", image: saplingIllustration }
];

function getDisplayName(profile) {
  const rawName = profile?.nome || profile?.email?.split("@")[0] || "";
  const firstName = rawName.trim().split(" ")[0];

  if (!firstName) {
    return "";
  }

  return firstName.charAt(0).toUpperCase() + firstName.slice(1);
}

function Pagination({ step }) {
  return (
    <div className="intro-dots" aria-label={`Etapa ${step} de 3`}>
      {[1, 2, 3].map((item) => (
        <span key={item} className={item === step ? "active" : ""} aria-hidden="true" />
      ))}
    </div>
  );
}

function StageOne({ name, onNext }) {
  return (
    <section className="intro-shell" aria-labelledby="intro-title">
      <div className="intro-hero">
        <div className="intro-copy">
          <span className="intro-kicker">{name ? `Olá, ${name}` : "Olá"}</span>
          <h1 id="intro-title" tabIndex="-1">Sua jornada sustentável começa agora.</h1>
          <p>
            O EcoTree transforma pequenas atitudes em uma evolução visual,
            simples e motivadora.
          </p>

          <div className="intro-actions">
            <button className="redesign-primary-button" type="button" onClick={onNext}>
              Próximo
            </button>
            <span>1 de 3</span>
          </div>
        </div>

        <article className="intro-tree-panel" aria-label="Estágio inicial da EcoTree">
          <div className="intro-tree-copy">
            <span>Nível 1</span>
            <h2>SEMENTE</h2>
            <p>
              Sua EcoTree cresce conforme você registra ações, cumpre metas
              e mantém consistência.
            </p>
            <div
              className="intro-progress-track"
              role="progressbar"
              aria-label="Progresso da semente"
              aria-valuemin="0"
              aria-valuemax="100"
              aria-valuenow="32"
            >
              <span />
            </div>
            <small>Próximo estágio: Broto</small>
          </div>

          <div className="intro-tree-visual" aria-hidden="true">
            <span className="intro-tree-moon" />
            <span className="intro-tree-trunk" />
            <span className="intro-tree-crown intro-tree-crown-one" />
            <span className="intro-tree-crown intro-tree-crown-two" />
            <span className="intro-tree-crown intro-tree-crown-three" />
            <span className="intro-tree-ground" />
          </div>
        </article>
      </div>

      <div className="intro-section-heading">
        <h2>Tudo que você precisa em um só lugar</h2>
        <p>Uma experiência organizada para acompanhar seu impacto sem complicação.</p>
      </div>

      <div className="intro-feature-grid">
        {introCards.map((card) => (
          <article className="intro-feature-card" key={card.id}>
            <span className={`intro-card-badge ${card.tone}`} aria-hidden="true">
              {card.badge}
            </span>
            <h3>{card.title}</h3>
            <p>{card.text}</p>
            <strong>Saiba mais</strong>
          </article>
        ))}
      </div>

      <footer className="intro-footer intro-footer-first">
        <Pagination step={1} />
      </footer>
    </section>
  );
}

function StageTwo({ onBack, onNext }) {
  return (
    <section className="intro-stage-shell" aria-labelledby="intro-title">
      <div className="intro-stage-main">
        <div className="intro-copy intro-stage-copy">
          <span className="intro-eyebrow">PASSO 2 · ORGANIZE</span>
          <h1 id="intro-title" tabIndex="-1">Organize suas finanças sem complicação.</h1>
          <p>
            Registre entradas e saídas, acompanhe seu saldo e transforme
            objetivos em metas possíveis para o seu dia a dia.
          </p>
          <div className="intro-actions">
            <button className="redesign-primary-button" type="button" onClick={onNext}>
              Próximo
            </button>
            <span>2 de 3</span>
          </div>
        </div>

        <article className="intro-financial-panel" aria-labelledby="financial-panel-title">
          <h2 id="financial-panel-title">Sua visão financeira</h2>
          <p>Informações importantes reunidas de um jeito simples.</p>

          <div className="intro-balance-card">
            <span>SALDO VERDE</span>
            <strong>R$ 380,00</strong>
            <small>+ R$ 80 guardados neste mês</small>
          </div>

          <div className="intro-metrics">
            <div>
              <span>REGISTROS</span>
              <strong>12 no mês</strong>
            </div>
            <div>
              <span>METAS ATIVAS</span>
              <strong>2 em andamento</strong>
            </div>
          </div>

          <div className="intro-goal-card">
            <strong>Reserva de emergência · 40%</strong>
            <div aria-hidden="true"><span /></div>
            <small>R$ 80 de R$ 200</small>
          </div>
        </article>
      </div>

      <footer className="intro-stage-footer">
        <button className="intro-back" type="button" onClick={onBack}>Voltar</button>
        <Pagination step={2} />
        <button className="intro-continue" type="button" onClick={onNext}>Próximo</button>
      </footer>
    </section>
  );
}

function StageThree({ onBack, onFinish }) {
  return (
    <section className="intro-stage-shell" aria-labelledby="intro-title">
      <div className="intro-stage-main">
        <div className="intro-copy intro-stage-copy">
          <span className="intro-eyebrow">PASSO 3 · CULTIVE</span>
          <h1 id="intro-title" tabIndex="-1">Cultive sua evolução, um passo de cada vez.</h1>
          <p>
            Cada registro, meta e hábito fortalece sua pontuação. Com constância,
            sua EcoTree passa de Semente para Broto, Muda e novos estágios.
          </p>
          <div className="intro-actions">
            <button className="redesign-primary-button" type="button" onClick={onFinish}>
              Entrar no EcoTree
            </button>
            <span>3 de 3</span>
          </div>
        </div>

        <article className="intro-growth-panel" aria-labelledby="growth-panel-title">
          <h2 id="growth-panel-title">Sua árvore cresce com você</h2>
          <p>A evolução acontece com pequenas escolhas e constância.</p>

          <ol className="intro-growth-stages" aria-label="Semente, Broto e Muda">
            {growthStages.map((stage) => (
              <li key={stage.id}>
                <img src={stage.image} alt="" aria-hidden="true" />
                <strong>{stage.label}</strong>
                <span>{stage.level}</span>
              </li>
            ))}
          </ol>

          <div className="intro-growth-message">
            <strong>A árvore cresce com constância</strong>
            <span>Não é competição: cada pequena escolha já fortalece sua jornada.</span>
          </div>
        </article>
      </div>

      <footer className="intro-stage-footer">
        <button className="intro-back" type="button" onClick={onBack}>Voltar</button>
        <Pagination step={3} />
        <button className="intro-continue" type="button" onClick={onFinish}>Começar</button>
      </footer>
    </section>
  );
}

export default function Introduction({ onFinish, profile }) {
  const [step, setStep] = useState(1);
  const [direction, setDirection] = useState("forward");
  const contentRef = useRef(null);
  const name = getDisplayName(profile);

  function goToStep(nextStep) {
    setDirection(nextStep > step ? "forward" : "backward");
    setStep(nextStep);
  }

  useEffect(() => {
    contentRef.current?.querySelector("h1")?.focus({ preventScroll: true });
  }, [step]);

  return (
    <main className="intro-screen">
      <header className="intro-topbar">
        <BrandLockup />
        {step < 3 && (
          <button className="intro-skip" type="button" onClick={onFinish}>
            Pular introdução
          </button>
        )}
      </header>

      <div
        className={`intro-step-transition intro-step-${direction}`}
        key={step}
        ref={contentRef}
      >
        {step === 1 && <StageOne name={name} onNext={() => goToStep(2)} />}
        {step === 2 && (
          <StageTwo onBack={() => goToStep(1)} onNext={() => goToStep(3)} />
        )}
        {step === 3 && <StageThree onBack={() => goToStep(2)} onFinish={onFinish} />}
      </div>
    </main>
  );
}

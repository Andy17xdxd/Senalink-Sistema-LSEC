import { useState } from 'react';
import logoSenaLink from './assets/logo-señalik.png';
import logoUce from './assets/logo-uce.png';
import portadaImage from './assets/portada-imagen.png';
import './AccessGate.css';

const CONNECTION_ONE = 'M-90 570C105 435 195 720 382 572S660 400 815 530s315 210 510 38 245-192 310-160';
const CONNECTION_TWO = 'M-60 300c185 135 290-78 455 45s252 195 415 68 280-180 440-55 213 155 330 62';
const CONNECTION_THREE = 'M90 930c70-230 210-325 365-275s237 137 384 25 230-280 385-203 166 103 290 34';

function ConnectionLines() {
  return (
    <svg
      className="connection-lines"
      viewBox="0 0 1440 900"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
      focusable="false"
    >
      <path className="connection-wave wave-one" d={CONNECTION_ONE} />
      <path className="connection-wave wave-two" d={CONNECTION_TWO} />
      <path className="connection-wave wave-three" d={CONNECTION_THREE} />
      <path className="connection-path path-one" d={CONNECTION_ONE} />
      <path className="connection-path path-two" d={CONNECTION_TWO} />
      <path className="connection-path path-three" d={CONNECTION_THREE} />
      <g className="connection-nodes">
        <circle cx="105" cy="494" r="4" />
        <circle cx="382" cy="572" r="5" />
        <circle cx="815" cy="530" r="4" />
        <circle cx="1325" cy="408" r="5" />
        <circle cx="395" cy="345" r="4" />
        <circle cx="810" cy="413" r="5" />
        <circle cx="1250" cy="358" r="4" />
        <circle cx="455" cy="655" r="4" />
        <circle cx="839" cy="680" r="5" />
        <circle cx="1224" cy="477" r="4" />
      </g>
      <g className="moving-nodes">
        <circle className="moving-node moving-node-blue" r="4">
          <animateMotion dur="32s" repeatCount="indefinite" path={CONNECTION_ONE} />
          <animate attributeName="opacity" values="0.2;0.75;0.25;0.65;0.2" dur="8s" repeatCount="indefinite" />
        </circle>
        <circle className="moving-node moving-node-orange" r="3.5">
          <animateMotion dur="39s" begin="-13s" repeatCount="indefinite" path={CONNECTION_TWO} />
          <animate attributeName="opacity" values="0.15;0.65;0.2;0.7;0.15" dur="10s" begin="-3s" repeatCount="indefinite" />
        </circle>
        <circle className="moving-node moving-node-blue" r="3">
          <animateMotion dur="44s" begin="-21s" repeatCount="indefinite" path={CONNECTION_THREE} />
          <animate attributeName="opacity" values="0.15;0.6;0.2;0.7;0.15" dur="9s" begin="-5s" repeatCount="indefinite" />
        </circle>
      </g>
    </svg>
  );
}

function InstitutionalHeader({ loginOpen }) {
  return (
    <header
      className={`institutional-header${loginOpen ? ' login-header' : ' institutional-cover-header'}`}
      aria-label="Instituciones participantes"
    >
      {loginOpen ? (
        <img className="uce-crest" src={logoUce} alt="Escudo oficial de la Universidad Central del Ecuador" />
      ) : (
        <p className="cover-institutional-label">UCE - Hospital del Día</p>
      )}
    </header>
  );
}

function Brand({ loginOpen }) {
  return (
    <div className={`access-brand${loginOpen ? ' login-open' : ''}`}>
      <div className="brand-lockup">
        <img className="brand-mark" src={logoSenaLink} alt="" aria-hidden="true" />
        {loginOpen ? (
          <h1 className="brand-name" aria-label="SeñaLink">Seña<span>Link</span></h1>
        ) : (
          <p className="brand-name" aria-label="SeñaLink">Seña<span>Link</span></p>
        )}
      </div>
      {loginOpen && <p className="brand-tagline">Comunicación sin barreras</p>}
    </div>
  );
}

function WelcomeContent({ onOpenLogin }) {
  return (
    <section className="welcome-content" aria-labelledby="welcome-heading">
      <h1 id="welcome-heading">Puente de Comunicación Bidireccional</h1>
      <p>Tecnología accesible para facilitar la comunicación entre el personal médico y los pacientes de la comunidad sorda mediante LSEC.</p>
      <button className="primary-access-button" type="button" onClick={onOpenLogin}>
        Iniciar sesión
        <svg viewBox="0 0 20 20" aria-hidden="true" focusable="false"><path d="M4 10h11M10 5l5 5-5 5" /></svg>
      </button>
    </section>
  );
}

function WelcomeArtwork() {
  return (
    <div className="welcome-art" aria-hidden="true">
      <img src={portadaImage} alt="" />
    </div>
  );
}

function AccessGate({ onDemoEnter }) {
  const [loginOpen, setLoginOpen] = useState(() => new URLSearchParams(window.location.search).get('acceso') === 'login');
  const [passwordVisible, setPasswordVisible] = useState(false);
  const [notice, setNotice] = useState('');

  const openLogin = () => {
    setNotice('');
    setLoginOpen(true);
  };

  const handleLogin = (event) => {
    event.preventDefault();
    onDemoEnter();
  };

  return (
    <main className={`access-shell${loginOpen ? ' is-login' : ''}`}>
      <ConnectionLines />
      <div className="brand-panel" aria-hidden="true">
      </div>
      <InstitutionalHeader loginOpen={loginOpen} />
      <Brand loginOpen={loginOpen} />
      {!loginOpen && (
        <>
          <WelcomeContent onOpenLogin={openLogin} />
          <WelcomeArtwork />
        </>
      )}

      {loginOpen && (
        <>
        <section className="login-panel" aria-labelledby="login-heading">
          <div className="login-content">
            <h1 id="login-heading">Iniciar sesión</h1>
            <p className="login-intro">Acceso institucional para el personal del Hospital del Día UCE.</p>

            <form className="login-form" onSubmit={handleLogin}>
              <label htmlFor="institutional-user">Usuario o correo institucional</label>
              <input
                id="institutional-user"
                name="username"
                type="text"
                autoComplete="username"
                placeholder="nombre@uce.edu.ec"
                required
              />

              <div className="password-label-row">
                <label htmlFor="institutional-password">Contraseña</label>
                <button
                  className="password-toggle"
                  type="button"
                  onClick={() => setPasswordVisible((visible) => !visible)}
                  aria-label={passwordVisible ? 'Ocultar contraseña' : 'Mostrar contraseña'}
                  aria-pressed={passwordVisible}
                >
                  {passwordVisible ? 'Ocultar' : 'Mostrar'}
                </button>
              </div>
              <input
                id="institutional-password"
                name="password"
                type={passwordVisible ? 'text' : 'password'}
                autoComplete="current-password"
                placeholder="Ingresar contraseña"
                required
              />

              <button
                className="recover-password"
                type="button"
                onClick={() => setNotice('La recuperación de contraseña estará disponible al conectar el servicio institucional.')}
              >
                ¿Olvidaste tu contraseña?
              </button>

              <button className="submit-access-button" type="submit">Ingresar al sistema</button>
              <button className="back-to-welcome" type="button" onClick={() => setLoginOpen(false)}>
                <svg viewBox="0 0 20 20" aria-hidden="true" focusable="false"><path d="M16 10H5m5 5-5-5 5-5" /></svg>
                Volver
              </button>
            </form>

            <p className="demo-note">
              Modo demostración: las credenciales no se envían ni se verifican.
            </p>
            {notice && <p className="access-notice" role="status">{notice}</p>}
          </div>
        </section>
        </>
      )}
    </main>
  );
}

export default AccessGate;

import { useEffect, useRef } from 'react';
import logoSenaLink from '../assets/logo-señalik.png';

function PatientDisplay({
  message,
  isPaused,
  onTogglePause,
  onRepeat,
  onBack,
  separateWindow = false,
}) {
  const titleRef = useRef(null);

  useEffect(() => {
    titleRef.current?.focus();
  }, [message]);

  return (
    <main className={`patient-display-screen${separateWindow ? ' standalone-display' : ''}`}>
      <header className="patient-display-topbar">
        <div className="brand">
          <img className="logo-mark" src={logoSenaLink} alt="" aria-hidden="true" />
          <div>
            <h1>Seña<span>Link</span></h1>
            <p>Comunicación sin barreras</p>
          </div>
        </div>
        <span className="patient-view-label">Vista para el paciente</span>
      </header>

      <section className="patient-display-card" aria-labelledby="patient-display-title">
        <div className="patient-display-content">
          <p className="patient-display-kicker">Respuesta de recepción</p>
          <div className="patient-display-message" aria-live="polite" aria-atomic="true">
            <h2 id="patient-display-title" ref={titleRef} tabIndex={-1}>
              {message || 'La respuesta aparecerá aquí cuando recepción la envíe.'}
            </h2>
          </div>
          <div className="patient-rotate-prompt">
            <svg className="rotate-symbol" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
              <path d="M20 7v5h-5M4 17v-5h5" />
              <path d="M5.8 9A7 7 0 0 1 18 7l2 2M4 15l2 2a7 7 0 0 0 12.2-2" />
            </svg>
            <p>GIRE LA PANTALLA HACIA EL PACIENTE</p>
          </div>
        </div>

        <div className="patient-display-actions">
          <button type="button" className="btn-repeat-display" onClick={onRepeat} disabled={!message}>
            <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
              <path d="M20 7v5h-5M4 17v-5h5" />
              <path d="M5.8 9A7 7 0 0 1 18 7l2 2M4 15l2 2a7 7 0 0 0 12.2-2" />
            </svg>
            <span>Repetir</span>
          </button>
          <button type="button" className="btn-pause-display" onClick={onTogglePause} aria-pressed={isPaused}>
            {isPaused ? (
              <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                <path d="m8 5 11 7-11 7z" />
              </svg>
            ) : (
              <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                <path d="M8 5v14M16 5v14" />
              </svg>
            )}
            <span>{isPaused ? 'Reanudar' : 'Pausar'}</span>
          </button>
          <button type="button" className="btn-back-reception" onClick={onBack}>
            {separateWindow ? 'Cerrar pantalla' : '← Volver a recepción'}
          </button>
        </div>
      </section>
    </main>
  );
}

export default PatientDisplay;

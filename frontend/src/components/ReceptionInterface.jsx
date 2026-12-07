import { useState } from 'react';
import FRASES_RECEPCION from '../data/receptionPhrases.js';
import logoSenaLink from '../assets/logo-señalik.png';

function ReceptionInterface({
  videoRef,
  camaraActiva,
  errorCamara,
  toggleCamara,
  vozActiva,
  onToggleVoz,
  mensajePersonal,
  onMensajeChange,
  respuestaVisualPendiente,
  onSelectQuickResponse,
  onSendResponse,
  historial,
  traduccionPaciente,
  onPatientDemo,
  onOpenPatientWindow,
  patientWindowOpen,
  patientWindowError,
  onLogout,
}) {
  const [activeSection, setActiveSection] = useState('captura');

  return (
    <div className="app-wrapper">
      <header className="topbar">
        <div className="brand">
          <img className="logo-mark" src={logoSenaLink} alt="Logotipo de SeñaLink" />
          <div>
            <h1>Seña<span>Link</span></h1>
            <p>Puente de Comunicación Bidireccional · LSEC</p>
          </div>
        </div>

        <div className="topbar-actions">
          <button
            type="button"
            className={`btn-voz ${vozActiva ? 'activa' : ''}`}
            onClick={onToggleVoz}
            aria-pressed={vozActiva}
          >
            Voz en recepción: {vozActiva ? 'activada' : 'silenciada'}
          </button>
          <button
            type="button"
            className={`btn-open-display${patientWindowOpen ? ' is-open' : ''}`}
            onClick={onOpenPatientWindow}
            aria-pressed={patientWindowOpen}
            aria-label={patientWindowOpen ? 'La segunda pantalla está abierta' : 'Abrir segunda pantalla'}
          >
            {patientWindowOpen ? (
              <>
                <svg viewBox="0 0 20 20" aria-hidden="true" focusable="false">
                  <path d="m4 10.5 3.7 3.7L16 6" />
                </svg>
                <span>Pantalla abierta</span>
              </>
            ) : (
              <span>Abrir segunda pantalla</span>
            )}
          </button>
          <button type="button" className="btn-logout" onClick={onLogout}>
            <svg viewBox="0 0 20 20" aria-hidden="true" focusable="false">
              <path d="M8 3H4.5A1.5 1.5 0 0 0 3 4.5v11A1.5 1.5 0 0 0 4.5 17H8M12 6l4 4-4 4M7 10h9" />
            </svg>
            <span>Cerrar sesión</span>
          </button>
        </div>
      </header>

      <nav className="reception-navigation" aria-label="Secciones de recepción">
        {[
          ['captura', 'Captura'],
          ['respuestas', 'Respuestas rápidas'],
          ['historial', 'Historial'],
        ].map(([section, label]) => (
          <button
            key={section}
            type="button"
            className={activeSection === section ? 'is-active' : ''}
            aria-pressed={activeSection === section}
            onClick={() => setActiveSection(section)}
          >
            {label}
          </button>
        ))}
      </nav>

      {patientWindowError && (
        <p className="patient-window-error" role="status">
          {patientWindowError}
        </p>
      )}

      <main className={`workspace workspace-${activeSection}`}>
        <section className="panel camera-panel" aria-labelledby="camera-title" hidden={activeSection !== 'captura'}>
          <div className="panel-header header-cobalto">
            <div>
              <h2 id="camera-title">Captura de Lenguaje de Señas</h2>
            </div>
            <button
              type="button"
              onClick={toggleCamara}
              className={`btn-camara ${camaraActiva ? 'apagar' : 'encender'}`}
              aria-pressed={camaraActiva}
            >
              {camaraActiva ? 'Detener cámara' : 'Activar cámara'}
            </button>
          </div>

          <div className="panel-body camera-body">
            <div className="camera-stage" data-active={camaraActiva}>
              {errorCamara ? (
                <p className="camera-error" role="alert">{errorCamara}</p>
              ) : (
                <video
                  ref={videoRef}
                  autoPlay
                  playsInline
                  muted
                  aria-label="Vista previa de la cámara del paciente"
                  className={camaraActiva ? 'video-live' : 'video-hidden'}
                />
              )}
              {!camaraActiva && !errorCamara && (
                <div className="camera-placeholder">
                  <svg className="camera-icon" viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M4 7.5h3l1.4-2h7.2l1.4 2h3a1.5 1.5 0 0 1 1.5 1.5v9a1.5 1.5 0 0 1-1.5 1.5h-16A1.5 1.5 0 0 1 2.5 18v-9A1.5 1.5 0 0 1 4 7.5Z" />
                    <circle cx="12" cy="13" r="3.5" />
                  </svg>
                  <p>Cámara en espera</p>
                  <small>Actívala para iniciar la captura del paciente.</small>
                </div>
              )}
              {camaraActiva && <span className="camera-live-badge">Cámara activa</span>}
            </div>

          </div>
        </section>

        <section className="panel tool-panel" aria-labelledby="quick-responses-title" hidden={activeSection !== 'respuestas'}>
            <div className="tool-panel-heading">
              <h2 id="quick-responses-title">Respuestas rápidas</h2>
              <p>Selecciona una frase para prepararla antes de enviarla.</p>
            </div>
            <div className="frases-grid">
              {FRASES_RECEPCION.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={`frase-btn${mensajePersonal === item.texto ? ' seleccionada' : ''}`}
                  aria-pressed={mensajePersonal === item.texto}
                  onClick={() => {
                    onSelectQuickResponse(item.texto, item.sena);
                    setActiveSection('captura');
                  }}
                >
                  {item.texto}
                </button>
              ))}
            </div>
        </section>

        <div className="capture-response-column" hidden={activeSection !== 'captura'}>
          <section className="panel tool-panel transcription-panel" aria-labelledby="transcription-title">
            <div className="info-box-heading">
              <span className="camera-status-dot" aria-hidden="true" />
              <h2 className="box-label" id="transcription-title">Transcripción recibida</h2>
            </div>
            <p className="traduccion-texto" aria-live="polite">{traduccionPaciente}</p>
          </section>

          <section className="panel tool-panel custom-message-panel" aria-labelledby="custom-message-title">
            <div className="tool-panel-heading">
              <h2 id="custom-message-title">Mensaje personalizado</h2>
              <p>El mensaje se mostrará en la pantalla al paciente.</p>
            </div>
            <form className="custom-form" onSubmit={onSendResponse}>
              <label className="sr-only" htmlFor="patient-message">Mensaje para el paciente</label>
              <textarea
                id="patient-message"
                rows="3"
                maxLength="500"
                placeholder="Escribe aquí una respuesta para el paciente..."
                value={mensajePersonal}
                onChange={(event) => onMensajeChange(event.target.value)}
              />
              <div className="custom-form-footer">
                <span className="character-count">{mensajePersonal.length}/500</span>
                <button type="submit" className="btn-enviar" disabled={!mensajePersonal.trim()}>
                  Enviar respuesta
                </button>
              </div>
              {respuestaVisualPendiente && <span className="prepared-note">Respuesta rápida lista para enviar</span>}
            </form>
          </section>
        </div>

        <section className="panel tool-panel history-panel" aria-labelledby="conversation-title" hidden={activeSection !== 'historial'}>
            <div className="tool-panel-heading history-heading">
              <div>
                <h2 id="conversation-title">Historial de conversación</h2>
              </div>
              <span className="history-count">{historial.length} {historial.length === 1 ? 'mensaje' : 'mensajes'}</span>
            </div>
            <ol className="historial-feed" aria-live="polite" aria-relevant="additions">
              {historial.map((msg) => (
                <li key={msg.id} className={`feed-item ${msg.emisor}`}>
                  <div className="feed-item-meta">
                    <strong>{msg.emisor === 'paciente' ? 'Paciente' : msg.emisor === 'personal' ? 'Recepción' : 'Sistema'}</strong>
                    {msg.creado && (
                      <time dateTime={msg.creado}>
                        {new Intl.DateTimeFormat('es-EC', { hour: '2-digit', minute: '2-digit' }).format(new Date(msg.creado))}
                      </time>
                    )}
                  </div>
                  <p>{msg.texto}</p>
                </li>
              ))}
            </ol>
        </section>
      </main>
    </div>
  );
}

export default ReceptionInterface;

import { useEffect, useRef, useState } from 'react';
import './App.css';
import AccessGate from './AccessGate.jsx';
import PatientDisplay from './components/PatientDisplay.jsx';
import ReceptionInterface from './components/ReceptionInterface.jsx';

const PATIENT_CHANNEL = 'senalink-patient-display';
const IS_SEPARATE_PATIENT_WINDOW = new URLSearchParams(window.location.search).get('vista') === 'paciente';

const crearEntrada = (emisor, texto) => ({
  id: globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`,
  emisor,
  texto,
  creado: new Date().toISOString(),
});

function App() {
  const [vista, setVista] = useState('acceso');
  const [presentacionPausada, setPresentacionPausada] = useState(false);
  const [respuestaPaciente, setRespuestaPaciente] = useState('');
  const [camaraActiva, setCamaraActiva] = useState(false);
  const [errorCamara, setErrorCamara] = useState('');
  const [vozActiva, setVozActiva] = useState(true);
  const [traduccionPaciente, setTraduccionPaciente] = useState('Esperando señas del paciente...');
  const [mensajePersonal, setMensajePersonal] = useState('');
  const [respuestaVisualPendiente, setRespuestaVisualPendiente] = useState('');
  const [historial, setHistorial] = useState(() => [
    crearEntrada('sistema', 'Módulo de recepción inclusiva activo (LSEC ↔ Español).'),
  ]);
  const [patientWindowOpen, setPatientWindowOpen] = useState(false);
  const [patientWindowError, setPatientWindowError] = useState('');
  const videoRef = useRef(null);
  const patientChannelRef = useRef(null);
  const patientWindowRef = useRef(null);
  const currentMessageRef = useRef(respuestaPaciente);
  const currentPauseRef = useRef(presentacionPausada);

  const publicarEstadoPaciente = (message = currentMessageRef.current, isPaused = currentPauseRef.current) => {
    patientChannelRef.current?.postMessage({
      type: 'display-state',
      message,
      isPaused,
    });
  };

  useEffect(() => {
    currentMessageRef.current = respuestaPaciente;
    currentPauseRef.current = presentacionPausada;
  }, [respuestaPaciente, presentacionPausada]);

  useEffect(() => {
    if (!('BroadcastChannel' in window)) return undefined;

    const channel = new BroadcastChannel(PATIENT_CHANNEL);
    patientChannelRef.current = channel;

    if (IS_SEPARATE_PATIENT_WINDOW) {
      channel.onmessage = ({ data }) => {
        if (data?.type === 'display-state') {
          if (data.message !== currentMessageRef.current) window.speechSynthesis?.cancel();
          currentMessageRef.current = data.message;
          currentPauseRef.current = data.isPaused;
          setRespuestaPaciente(data.message);
          setPresentacionPausada(data.isPaused);
        }
        if (data?.type === 'session-ended') {
          window.speechSynthesis?.cancel();
          window.close();
          setRespuestaPaciente('');
          setPresentacionPausada(false);
        }
      };
      channel.postMessage({ type: 'state-request' });
    } else {
      channel.onmessage = ({ data }) => {
        if (data?.type === 'state-request') {
          if (patientWindowRef.current && !patientWindowRef.current.closed) setPatientWindowOpen(true);
          publicarEstadoPaciente();
        }
        if (data?.type === 'patient-pause') {
          currentPauseRef.current = data.isPaused;
          setPresentacionPausada(data.isPaused);
          publicarEstadoPaciente();
        }
      };
    }

    return () => {
      channel.close();
      patientChannelRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!patientWindowOpen) return undefined;
    const checkPatientWindow = window.setInterval(() => {
      if (!patientWindowRef.current || patientWindowRef.current.closed) {
        patientWindowRef.current = null;
        setPatientWindowOpen(false);
      }
    }, 700);
    return () => window.clearInterval(checkPatientWindow);
  }, [patientWindowOpen]);

  useEffect(() => () => {
    const stream = videoRef.current?.srcObject;
    stream?.getTracks().forEach((track) => track.stop());
    window.speechSynthesis?.cancel();
  }, []);

  const hablarTexto = (texto) => {
    if (!vozActiva || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(texto);
    utterance.lang = 'es-EC';
    utterance.rate = 1;
    window.speechSynthesis.speak(utterance);
  };

  const repetirRespuesta = () => {
    if (!respuestaPaciente || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(respuestaPaciente);
    utterance.lang = 'es-EC';
    utterance.rate = 1;
    utterance.onstart = () => {
      if (presentacionPausada) window.speechSynthesis.pause();
    };
    window.speechSynthesis.speak(utterance);
  };

  const alternarPausa = () => {
    const nextPaused = !presentacionPausada;
    if ('speechSynthesis' in window) {
      if (nextPaused) window.speechSynthesis.pause();
      else window.speechSynthesis.resume();
    }
    setPresentacionPausada(nextPaused);
    currentPauseRef.current = nextPaused;
    if (IS_SEPARATE_PATIENT_WINDOW) {
      patientChannelRef.current?.postMessage({ type: 'patient-pause', isPaused: nextPaused });
    } else {
      publicarEstadoPaciente();
    }
  };

  const toggleCamara = async () => {
    if (camaraActiva) {
      const stream = videoRef.current?.srcObject;
      stream?.getTracks().forEach((track) => track.stop());
      setCamaraActiva(false);
      return;
    }

    try {
      setErrorCamara('');
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      if (videoRef.current) videoRef.current.srcObject = stream;
      setCamaraActiva(true);
    } catch {
      setErrorCamara('No se pudo acceder a la cámara. Verifica los permisos en tu navegador.');
    }
  };

  const procesarSenaPaciente = (frase) => {
    setTraduccionPaciente(frase);
    setHistorial((prev) => [...prev, crearEntrada('paciente', frase)]);
    hablarTexto(frase);
  };

  const enviarRespuestaPersonal = (event) => {
    event.preventDefault();
    const respuesta = mensajePersonal.trim();
    if (!respuesta) return;

    // window.open must run synchronously in the submit gesture or browsers may block it.
    const patientWindowReady = abrirPantallaPaciente();

    setHistorial((prev) => [...prev, crearEntrada('personal', respuesta)]);
    window.speechSynthesis?.cancel();
    currentMessageRef.current = respuesta;
    currentPauseRef.current = true;
    setRespuestaPaciente(respuesta);
    setPresentacionPausada(true);
    setMensajePersonal('');
    setRespuestaVisualPendiente('');
    if (patientWindowReady) publicarEstadoPaciente(respuesta, true);
  };

  const abrirPantallaPaciente = () => {
    setPatientWindowError('');
    if (!('BroadcastChannel' in window)) {
      patientWindowRef.current = null;
      setPatientWindowOpen(false);
      setPatientWindowError('Este navegador no permite sincronizar la pantalla del paciente.');
      return false;
    }
    if (patientWindowRef.current && !patientWindowRef.current.closed) {
      try {
        patientWindowRef.current.focus();
        setPatientWindowOpen(true);
        return true;
      } catch {
        patientWindowRef.current = null;
      }
    }

    try {
      const patientUrl = new URL(window.location.href);
      patientUrl.searchParams.delete('acceso');
      patientUrl.searchParams.set('vista', 'paciente');
      const openedWindow = window.open(
        patientUrl.href,
        'senalink-patient-display',
        'popup,width=1200,height=800',
      );
      if (!openedWindow || openedWindow.closed) {
        patientWindowRef.current = null;
        setPatientWindowOpen(false);
        setPatientWindowError('No se pudo abrir automáticamente. Permite las ventanas emergentes y pulsa «Abrir segunda pantalla».');
        return false;
      }
      patientWindowRef.current = openedWindow;
      setPatientWindowOpen(true);
      return true;
    } catch {
      patientWindowRef.current = null;
      setPatientWindowOpen(false);
      setPatientWindowError('No se pudo abrir automáticamente. Permite las ventanas emergentes y pulsa «Abrir segunda pantalla».');
      return false;
    }
  };

  const cerrarSesion = () => {
    const stream = videoRef.current?.srcObject;
    stream?.getTracks().forEach((track) => track.stop());
    if (videoRef.current) videoRef.current.srcObject = null;
    window.speechSynthesis?.cancel();

    try {
      patientChannelRef.current?.postMessage({ type: 'session-ended' });
      if (patientWindowRef.current && !patientWindowRef.current.closed) {
        patientWindowRef.current.close();
      }
    } catch {
      // El cambio de página también descarta cualquier vínculo local restante.
    }

    patientWindowRef.current = null;
    patientChannelRef.current?.close();
    patientChannelRef.current = null;
    setPatientWindowOpen(false);
    setPresentacionPausada(false);
    setRespuestaPaciente('');
    setCamaraActiva(false);
    setErrorCamara('');
    setVozActiva(true);
    setTraduccionPaciente('Esperando señas del paciente...');
    setMensajePersonal('');
    setRespuestaVisualPendiente('');
    setHistorial([crearEntrada('sistema', 'Módulo de recepción inclusiva activo (LSEC ↔ Español).')]);

    const loginUrl = new URL(window.location.href);
    loginUrl.searchParams.delete('vista');
    loginUrl.searchParams.set('acceso', 'login');
    window.location.replace(loginUrl.toString());
  };

  const volverDesdePaciente = () => {
    window.close();
  };

  const seleccionarRespuestaRapida = (texto, visual) => {
    setMensajePersonal(texto);
    setRespuestaVisualPendiente(visual);
  };

  if (IS_SEPARATE_PATIENT_WINDOW) {
    return (
      <PatientDisplay
        message={respuestaPaciente}
        isPaused={presentacionPausada}
        onTogglePause={alternarPausa}
        onRepeat={repetirRespuesta}
        onBack={volverDesdePaciente}
        separateWindow
      />
    );
  }

  if (vista !== 'comunicacion') {
    return <AccessGate onDemoEnter={() => setVista('comunicacion')} />;
  }

  return (
    <ReceptionInterface
      videoRef={videoRef}
      camaraActiva={camaraActiva}
      errorCamara={errorCamara}
      toggleCamara={toggleCamara}
      vozActiva={vozActiva}
      onToggleVoz={() => setVozActiva((active) => !active)}
      mensajePersonal={mensajePersonal}
      onMensajeChange={(text) => {
        setMensajePersonal(text);
        setRespuestaVisualPendiente('');
      }}
      respuestaVisualPendiente={respuestaVisualPendiente}
      onSelectQuickResponse={seleccionarRespuestaRapida}
      onSendResponse={enviarRespuestaPersonal}
      historial={historial}
      traduccionPaciente={traduccionPaciente}
      onPatientDemo={procesarSenaPaciente}
      onOpenPatientWindow={abrirPantallaPaciente}
      patientWindowOpen={patientWindowOpen}
      patientWindowError={patientWindowError}
      onLogout={cerrarSesion}
    />
  );
}

export default App;

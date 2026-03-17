/**
 * Shared WebSocket client + audio capture for the compliance monitor.
 */

const SAMPLE_RATE = 24000;
const CHUNK_MS = 250;
const CHUNK_SIZE = (SAMPLE_RATE * CHUNK_MS) / 1000; // samples per chunk

/**
 * Convert Float32 audio samples to PCM16 (Int16 LE) ArrayBuffer.
 */
function float32ToPCM16(float32Array) {
  const buffer = new ArrayBuffer(float32Array.length * 2);
  const view = new DataView(buffer);
  for (let i = 0; i < float32Array.length; i++) {
    const s = Math.max(-1, Math.min(1, float32Array[i]));
    view.setInt16(i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return buffer;
}

class MonitorSession {
  /**
   * @param {string} mode - "stt" or "speech"
   * @param {object} callbacks - { onStatus, onDelta, onCompleted, onAlert, onClear, onKeywordHint, onError }
   */
  constructor(mode, callbacks) {
    this.mode = mode;
    this.cb = callbacks;
    this.ws = null;
    this.audioContext = null;
    this.workletNode = null;
    this.stream = null;
    this.running = false;
  }

  get wsUrl() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    return `${proto}//${location.host}/ws/monitor/${this.mode}`;
  }

  async start() {
    if (this.running) return;

    // Open WebSocket
    this.ws = new WebSocket(this.wsUrl);
    this.ws.binaryType = "arraybuffer";

    this.ws.onmessage = (e) => this._handleMessage(e);
    this.ws.onerror = () => this.cb.onError?.("WS_ERROR", "WebSocket error");
    this.ws.onclose = () => {
      if (this.running) {
        this.cb.onError?.("WS_CLOSED", "Connection closed");
        this.running = false;
      }
    };

    await new Promise((resolve, reject) => {
      this.ws.onopen = resolve;
      this.ws.onerror = reject;
    });

    // Send start_session
    this.ws.send(JSON.stringify({ type: "start_session", mode: this.mode }));

    // Capture microphone
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        sampleRate: SAMPLE_RATE,
        channelCount: 1,
        echoCancellation: true,
        noiseSuppression: true,
      },
    });

    this.audioContext = new AudioContext({ sampleRate: SAMPLE_RATE });

    // Load AudioWorklet for low-latency PCM capture
    await this.audioContext.audioWorklet.addModule("/js/pcm-processor.js");
    this.workletNode = new AudioWorkletNode(this.audioContext, "pcm-processor");

    this.workletNode.port.onmessage = (e) => {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        const pcm16 = float32ToPCM16(e.data);
        this.ws.send(pcm16);
      }
    };

    const source = this.audioContext.createMediaStreamSource(this.stream);
    source.connect(this.workletNode);
    this.workletNode.connect(this.audioContext.destination);

    this.running = true;
  }

  async stop() {
    this.running = false;

    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type: "stop_session" }));
      this.ws.close();
    }
    this.ws = null;

    if (this.workletNode) {
      this.workletNode.disconnect();
      this.workletNode = null;
    }
    if (this.audioContext) {
      await this.audioContext.close();
      this.audioContext = null;
    }
    if (this.stream) {
      this.stream.getTracks().forEach((t) => t.stop());
      this.stream = null;
    }
  }

  _handleMessage(event) {
    if (typeof event.data !== "string") return;
    let msg;
    try {
      msg = JSON.parse(event.data);
    } catch {
      return;
    }

    switch (msg.type) {
      case "status":
        this.cb.onStatus?.(msg);
        break;
      case "transcript_delta":
        this.cb.onDelta?.(msg);
        break;
      case "transcript_completed":
        this.cb.onCompleted?.(msg);
        break;
      case "compliance_alert":
        this.cb.onAlert?.(msg);
        break;
      case "compliance_clear":
        this.cb.onClear?.(msg);
        break;
      case "keyword_hint":
        this.cb.onKeywordHint?.(msg);
        break;
      case "error":
        this.cb.onError?.(msg.code, msg.message);
        break;
    }
  }
}

// Export for use by other scripts
window.MonitorSession = MonitorSession;

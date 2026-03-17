/**
 * Side-by-side comparison logic — runs both modes simultaneously.
 */

class CompareController {
  constructor() {
    this.sttSession = null;
    this.speechSession = null;
  }

  /**
   * @param {object} sttCallbacks - callbacks for the STT panel
   * @param {object} speechCallbacks - callbacks for the Speech panel
   */
  async start(sttCallbacks, speechCallbacks) {
    this.sttSession = new MonitorSession("stt", sttCallbacks);
    this.speechSession = new MonitorSession("speech", speechCallbacks);

    // Start both in parallel — they share the mic via getUserMedia
    await Promise.all([this.sttSession.start(), this.speechSession.start()]);
  }

  async stop() {
    const tasks = [];
    if (this.sttSession) tasks.push(this.sttSession.stop());
    if (this.speechSession) tasks.push(this.speechSession.stop());
    await Promise.all(tasks);
    this.sttSession = null;
    this.speechSession = null;
  }

  get running() {
    return !!(this.sttSession?.running || this.speechSession?.running);
  }
}

window.CompareController = CompareController;

/**
 * AudioWorklet processor — buffers PCM samples and sends chunks to the main thread.
 */
class PCMProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.buffer = new Float32Array(0);
    // ~250ms chunks at 24kHz = 6000 samples
    this.chunkSize = 6000;
  }

  process(inputs) {
    const input = inputs[0];
    if (!input || !input[0]) return true;

    const channelData = input[0];

    // Append to buffer
    const newBuffer = new Float32Array(this.buffer.length + channelData.length);
    newBuffer.set(this.buffer);
    newBuffer.set(channelData, this.buffer.length);
    this.buffer = newBuffer;

    // Send chunks when we have enough
    while (this.buffer.length >= this.chunkSize) {
      const chunk = this.buffer.slice(0, this.chunkSize);
      this.port.postMessage(chunk);
      this.buffer = this.buffer.slice(this.chunkSize);
    }

    return true;
  }
}

registerProcessor("pcm-processor", PCMProcessor);

// Collects microphone samples into 100 ms blocks (at 16 kHz) off the main thread.
class PcmWorklet extends AudioWorkletProcessor {
  block = new Float32Array(1600)
  length = 0

  process([[channel]]) {
    for (const sample of channel ?? []) {
      this.block[this.length++] = sample
      if (this.length === this.block.length) {
        this.port.postMessage(this.block, [this.block.buffer])
        this.block = new Float32Array(1600)
        this.length = 0
      }
    }
    return true
  }
}
registerProcessor('pcm-worklet', PcmWorklet)

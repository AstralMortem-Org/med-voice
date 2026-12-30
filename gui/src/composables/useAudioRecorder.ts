import { useObjectUrl } from "@vueuse/core"

type TranscriptEvent =
  | {type: 'ready'}
  | {type: 'final' | 'partial', text: string}
  | {type: 'error', message: string}

export const useAudioRecorder = (onPhrase: (text: string) => void) => {
  const toast = useToast()
  const serverUrl = useState<string>('url')
  const token = useAuthToken()
  const status = ref<'idle' | 'starting' | 'recording' | 'stopping'>('idle')
  const partial = ref('')
  const level = ref(0)
  const seconds = ref(0)
  const audioBlob = shallowRef<Blob>()
  const audioURL = useObjectUrl(audioBlob)

  // Kept across stop/start, so the saved audio covers the whole text.
  let recorded: Int16Array<ArrayBuffer>[] = []
  let samples = 0
  let stream: MediaStream | undefined
  let context: AudioContext | undefined
  let socket: WebSocket | undefined

  const fail = (title: string, error: unknown) => {
    console.error(error)
    toast.add({ title, description: String((error as Error)?.message ?? error), color: 'error', icon: 'i-lucide-circle-alert' })
  }

  const onTranscript = (event: TranscriptEvent) => {
    partial.value = event.type === 'partial' ? event.text : ''
    if(event.type === 'final' && event.text) onPhrase(event.text)
  }

  // Resolves when the server is ready for audio.
  const connect = (language: string) => new Promise<void>((resolve, reject) => {
    const ws = socket = new WebSocket(`${serverUrl.value.replace(/^http/, 'ws')}/api/v1/asr/stream`)
    let message = "Втрачено з'єднання із сервером"
    ws.onopen = () => ws.send(JSON.stringify({token: token.value, language}))
    ws.onmessage = ({data}) => {
      const event: TranscriptEvent = JSON.parse(data)
      if(event.type === 'ready') resolve()
      else if(event.type === 'error') message = event.message
      else onTranscript(event)
    }
    ws.onclose = ({code}) => {
      if(socket === ws) socket = undefined
      if(status.value === 'starting') return reject(new Error(message))
      if(code !== 1000) fail('Розпізнавання перервано, аудіо збережено до цього моменту', message)
      finish()
    }
  })

  const onAudio = ({data}: MessageEvent<Float32Array<ArrayBuffer>>) => {
    const pcm = toInt16(data)
    recorded.push(pcm)
    samples += data.length
    seconds.value = Math.floor(samples / SAMPLE_RATE)
    level.value = Math.min(100, data.reduce((max, s) => Math.max(max, Math.abs(s)), 0) * 150)
    socket?.send(pcm)
  }

  const releaseMicrophone = async () => {
    const old = context
    stream?.getTracks().forEach(track => track.stop())
    stream = context = undefined
    level.value = 0
    await old?.close()
  }

  const startRecording = async (language: string) => {
    if(status.value !== 'idle') return
    status.value = 'starting'
    try{
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true }
      })
      context = new AudioContext({sampleRate: SAMPLE_RATE})
      await context.audioWorklet.addModule('/pcm-worklet.js')
      const worklet = new AudioWorkletNode(context, 'pcm-worklet', {numberOfOutputs: 0})
      worklet.port.onmessage = onAudio

      await connect(language)
      context.createMediaStreamSource(stream).connect(worklet)
      status.value = 'recording'
    }catch(error){
      await releaseMicrophone()
      status.value = 'idle'
      socket?.close()
      const noMicrophone = ['NotAllowedError', 'NotFoundError', 'NotReadableError'].includes((error as Error)?.name) || !navigator.mediaDevices
      fail(noMicrophone ? 'Немає доступу до мікрофона' : 'Не вдалося почати запис', error)
    }
  }

  // The server closes the connection once the last words are transcribed.
  const stopRecording = async () => {
    if(status.value !== 'recording') return
    status.value = 'stopping'
    await releaseMicrophone()
    if(socket) socket.send('stop')
    else await finish()
  }

  const finish = async () => {
    await releaseMicrophone()
    audioBlob.value = encodeWav(recorded)
    partial.value = ''
    status.value = 'idle'
  }

  const resetRecorder = () => {
    recorded = []
    samples = seconds.value = 0
    audioBlob.value = undefined
  }

  onBeforeUnmount(() => {
    releaseMicrophone()
    socket?.close(1000)
  })

  return {startRecording, stopRecording, resetRecorder, audioBlob, audioURL, status, partial, level, seconds}
}

export const useSummary = (conversation: Ref<string>) => {
  const {$backend} = useNuxtApp()
  let original = ""
  const isSummarizing = ref(false)
  const isSummarized = ref(false)

  const startSummarize = async () => {
    original = conversation.value
    isSummarizing.value = true
    let summary = ""
    try{
      const stream = await $backend('/api/v1/asr/summary', {
        method: 'POST',
        body: {text: original},
        responseType: 'stream'
      } as never) as unknown as ReadableStream<Uint8Array<ArrayBuffer>>
      const reader = stream.pipeThrough(new TextDecoderStream()).getReader()
      for(let part = await reader.read(); !part.done; part = await reader.read()){
        summary += part.value
        conversation.value = summary
      }
      isSummarized.value = true
    }catch(error){
      conversation.value = original
      backendError(error)
    }finally{
      isSummarizing.value = false
    }
  }

  const undoSummary = () => {
    conversation.value = original
    isSummarized.value = false
  }

  return {isSummarized, isSummarizing, startSummarize, undoSummary}
}

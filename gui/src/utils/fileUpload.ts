export default async(file: Blob, filePath: string, fileName: string) => {
  const formData = new FormData()
  formData.append("file", file, fileName)

  const {$backend} = useNuxtApp()
  return await $backend('/api/v1/files/upload', {
    method: "POST",
    query: {
      file_path: filePath,
      file_name: fileName
    },
    body: formData as never,
    cache: 'no-cache'
  })
}

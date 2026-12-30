/** The address of a clinic, e.g. "clinic.med-voice.com", as the origin of its server; undefined if it is not an address. */
export const serverUrl = (address: string) => {
  try{
    const url = new URL(/^https?:\/\//i.test(address.trim()) ? address.trim() : `https://${address.trim()}`)
    const isLocal = url.hostname === 'localhost' || url.hostname.endsWith('.localhost')
    // Medical data never goes over an open connection, except to a server on this computer.
    if(!isLocal) url.protocol = 'https:'
    return url.origin
  }catch{
    return undefined
  }
}

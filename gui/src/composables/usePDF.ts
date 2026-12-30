import { jsPDF } from "jspdf"
import { render, type Component } from "vue"
import robotoUrl from "~/assets/Roboto-Regular.ttf?url"

export const usePDF = () => {
    const generate = async (component: Component, props: object, filename: string) => {
        const el = document.createElement('div')
        render(h(component, props), el)
        const doc = new jsPDF('p', 'pt', 'a4')
        // jsPDF's own fonts have no Cyrillic; only the regular weight is bundled, so bold uses it too.
        const src = [{ url: robotoUrl, format: 'truetype' as const }]
        await doc.html(el, {
            width: 560,
            windowWidth: 560,
            margin: 16,
            autoPaging: 'text',
            fontFaces: [400, 700].map(weight => ({ family: 'Roboto', style: 'normal' as const, weight: weight as 400 | 700, src }))
        })
        render(null, el)
        // Windows forbids these characters in file names.
        doc.save(`${filename.replace(/[\\/:*?"<>|]/g, '-')}.pdf`)
    }

    return {generate}
}

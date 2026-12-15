// Only the installed catalogue supplies the style, never arbitrary CSS from a draft.
export function art(catalog,id){
 const tokens=catalog.styles.find(s=>s.id===id)?.tokens
 if(!tokens)return undefined
 const palette=['--bg','--fg','--accent'].map(k=>tokens[k])
 if(!palette.every(c=>/^#[0-9a-fA-F]{6}$/.test(c)))return undefined
 return {system:id,background:palette[0],foreground:palette[1],accent:palette[2]}
}

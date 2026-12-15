import {z} from 'zod';

const label=z.string().trim().min(1).max(80);
const hex=z.string().regex(/^#[0-9a-fA-F]{6}$/);
export const Art=z.strictObject({system:z.string().min(1).max(256),background:hex,foreground:hex,accent:hex});
export const Skill=z.strictObject({name:label.regex(/^[a-z0-9-]+$/), summary:z.string().max(600), sha256:z.string().regex(/^[a-f0-9]{64}$/)});
export const Cue=z.strictObject({
  version:z.literal(1),
  art:Art.optional(),
  project:z.strictObject({
    brief:z.string().trim().min(1).max(8000), template:label, design:label,
    component:z.string().max(240).nullable(), features:z.array(label).min(1).max(12)
  }),
  skills:z.array(Skill).max(80),
  selected:Skill.shape.name,
  framesPerFeature:z.number().int().min(30).max(300)
}).refine(c=>c.skills.some(s=>s.name===c.selected),'Skill must be in this catalog');
export type Cue=z.infer<typeof Cue>;
export const timing=(cue:Cue)=>({width:1280,height:720,fps:30,durationInFrames:cue.framesPerFeature*cue.project.features.length});
export function handoff(value:unknown) {
  const cue=Cue.parse(value);
  const skill=cue.skills.find(s=>s.name===cue.selected)!;
  return {cue,skill,timing:timing(cue),project:cue.project};
}

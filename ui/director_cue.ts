import {defineTool} from 'eve/tools';
import {z} from 'zod';
import {Cue,Skill,handoff} from './contract.ts';

const int=z.number().int();
export const request=z.strictObject({cue:Cue});
export const description='Validate a Director cue, identify the selected local skill, and calculate composition timing. No side effects.';
export default defineTool({
  description, inputSchema:request,
  outputSchema:z.strictObject({
    cue:Cue, skill:Skill, project:Cue.shape.project,
    timing:z.strictObject({width:int,height:int,fps:int,durationInFrames:int})
  }),
  execute({cue}){return handoff(cue)}
});

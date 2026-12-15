import {createKit,defineAction} from '@laurentium/eve-kit';
import {request,description} from './director_cue.ts';
import {handoff} from './contract.ts';

export const action=defineAction({
  name:'director_cue', readOnly:true, description, input:request,
  run:({cue})=>handoff(cue)
});
export const kit=createKit([action]);

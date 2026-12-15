import {defineTool} from 'eve/tools'
import {z} from 'zod'
export default defineTool({description:'Place ordered project beats on a frame clock. Intervals include first frame and exclude end frame.',
 inputSchema:z.strictObject({fps:z.number().int().min(1).max(120),steps:z.array(z.strictObject({label:z.string().min(1).max(260),frames:z.number().int().min(1).max(216000)})).min(1).max(16)}),
 execute:({steps,fps})=>{let n=0;const timeline=steps.map(({label,frames})=>({label,first:n,end:(n+=frames)}));return {timeline,fps,frames:n,seconds:n/fps}}})

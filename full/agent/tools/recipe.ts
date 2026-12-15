import {defineTool} from 'eve/tools'
import {z} from 'zod'
import {parts} from '../lib/index.ts'
export default defineTool({description:'Find actual component recipe IDs and districts in the pinned Harness catalogue.',
 inputSchema:z.strictObject({query:z.string().min(1).max(150)}),
 execute:({query})=>parts.filter(p=>(p.id+' '+p.title).toLowerCase().includes(query.toLowerCase())).slice(0,8)})

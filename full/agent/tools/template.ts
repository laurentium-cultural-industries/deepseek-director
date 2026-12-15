import {defineTool} from 'eve/tools'
import {z} from 'zod'
import {templates} from '../lib/index.ts'
export default defineTool({description:'List the available Eve templates or inspect the workflow and integration requirements of an exact slug.',
 inputSchema:z.strictObject({id:z.string().max(120).optional()}),
 execute:({id})=>id?templates.filter(t=>t.id===id):templates.map(t=>t.id)})

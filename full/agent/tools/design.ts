import {defineTool} from 'eve/tools'
import {z} from 'zod'
import {styles} from '../lib/index.ts'
export default defineTool({description:'Find local Eve design systems and their exact palette and type tokens by title or ID.',
 inputSchema:z.strictObject({query:z.string().min(1).max(150)}),
 execute:({query})=>styles.filter(s=>(s.id+' '+s.title).toLowerCase().includes(query.toLowerCase())).slice(0,5)})

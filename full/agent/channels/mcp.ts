import {mcpChannel} from 'eve/channels/mcp'
import {localDev} from 'eve/channels/auth'
export default mcpChannel({auth:localDev(),agent:false,tools:true,skills:true})

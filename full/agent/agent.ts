import {defineAgent} from 'eve'
import {deepseek} from '@ai-sdk/deepseek'
export default defineAgent({
  model:deepseek('deepseek-flash'),
  modelContextWindowTokens:256000,
  modelOptions:{providerOptions:{deepseek:{thinking:{type:'enabled'},reasoningEffort:'max'}}},
  defaultTools:false
})

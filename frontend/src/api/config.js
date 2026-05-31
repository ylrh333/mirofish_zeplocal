import request from './index'

export function getLlmConfig() {
  return request({
    url: '/api/config/llm',
    method: 'get'
  })
}

export function switchLlmConfig(provider, model) {
  return request({
    url: '/api/config/llm',
    method: 'post',
    data: { provider, model }
  })
}

import axios from 'axios'

const BASE = 'http://localhost:8000'

export const getPipelines  = ()              => axios.get(`${BASE}/pipelines`)
export const runPipeline   = (pipeline, payloads) => axios.post(`${BASE}/pipelines/run`, { pipeline, payloads })
export const getRunStatus  = (runId)         => axios.get(`${BASE}/runs/${runId}`)
export const getTaskResult = (runId, task)   => axios.get(`${BASE}/runs/${runId}/result/${task}`)
export const generatePipeline = (prompt)     => axios.post(`${BASE}/pipelines/generate`, { prompt })
export const getPipeline = (name) => axios.get(`${BASE}/pipelines/${name}`)
export const analyzeCSV  = (formData) => axios.post(`${BASE}/automl/analyze`, formData)
export const runAutoML   = (strategy) => axios.post(`${BASE}/automl/run`, { strategy })
export const getAutoMLResults = (runId) => axios.get(`${BASE}/automl/results/${runId}`)
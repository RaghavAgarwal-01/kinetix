import { useState } from 'react'
import { generatePipeline, runPipeline } from '../api'

export default function Generate() {
  const [prompt, setPrompt]     = useState('')
  const [result, setResult]     = useState(null)
  const [loading, setLoading]   = useState(false)
  const [runMsg, setRunMsg]     = useState('')

  async function handleGenerate() {
    setLoading(true)
    setResult(null)
    setRunMsg('')
    try {
      const r = await generatePipeline(prompt)
      setResult(r.data)
    } catch(e) {
      alert('Generation failed: ' + e.response?.data?.detail)
    }
    setLoading(false)
  }

  async function handleRun() {
    if (!result) return
    const r = await runPipeline(result.pipeline_name, {})
    setRunMsg(`Run started! run_id: ${r.data.run_id}`)
  }

  return (
    <div className="page">
      <h1>Generate Pipeline</h1>

      <div className="card">
        <textarea
          rows={3}
          placeholder="Describe your ML pipeline in plain English..."
          value={prompt}
          onChange={e => setPrompt(e.target.value)}
          style={{marginBottom:'1rem'}}
        />
        <button onClick={handleGenerate} disabled={loading || !prompt}>
          {loading ? 'Generating...' : '✨ Generate'}
        </button>
      </div>

      {result && (
        <div className="card">
          <p style={{marginBottom:'0.75rem'}}>
            <strong>{result.pipeline_name}</strong>
          </p>
          <pre>{result.yaml}</pre>
          <button onClick={handleRun} style={{marginTop:'1rem'}}>
            ▶ Run this Pipeline
          </button>
          {runMsg && (
            <p style={{marginTop:'0.75rem', color:'#4ade80', fontSize:'0.85rem'}}>
              {runMsg}
            </p>
          )}
        </div>
      )}
    </div>
  )
}
import { useState, useEffect, useRef } from 'react'
import { analyzeCSV, runAutoML, getAutoMLResults } from '../api'

export default function AutoML() {
  const [file, setFile]         = useState(null)
  const [analyzing, setAnalyzing] = useState(false)
  const [strategy, setStrategy] = useState(null)
  const [summary, setSummary]   = useState(null)
  const [runId, setRunId]       = useState(null)
  const [statuses, setStatuses] = useState({})
  const [results, setResults]   = useState(null)
  const [running, setRunning]   = useState(false)
  const pollRef = useRef(null)

  // Poll for results
  useEffect(() => {
    if (!runId) return

    pollRef.current = setInterval(async () => {
      const r = await getAutoMLResults(runId)
      setStatuses(r.data.statuses)

      const values = Object.values(r.data.statuses)
      const allDone = values.length >= 3 &&
                      values.every(s => s === 'SUCCESS' || s === 'FAILED')
      if (allDone) {
        clearInterval(pollRef.current)
        setRunning(false)
        setResults(r.data.results)
      }
    }, 800)

    return () => clearInterval(pollRef.current)
  }, [runId])

  async function handleAnalyze() {
    if (!file) return
    setAnalyzing(true)
    setStrategy(null)
    setSummary(null)
    setResults(null)
    setStatuses({})

    const formData = new FormData()
    formData.append('file', file)

    try {
      const r = await analyzeCSV(formData)
      setStrategy(r.data.strategy)
      setSummary(r.data.summary)
    } catch(e) {
      alert('Analysis failed: ' + e.response?.data?.detail)
    }
    setAnalyzing(false)
  }

  async function handleRun() {
    if (!strategy) return
    setRunning(true)
    setResults(null)
    setStatuses({})

    const r = await runAutoML(strategy)
    setRunId(r.data.run_id)
  }

  return (
    <div className="page">
      <h1>Auto ML</h1>

      {/* Upload */}
      <div className="card">
        <p style={{marginBottom:'0.75rem', color:'#94a3b8', fontSize:'0.9rem'}}>
          Upload any CSV — Kinetix will analyze it and train a model automatically
        </p>
        <div style={{display:'flex', gap:'1rem', alignItems:'center'}}>
          <input type="file" accept=".csv"
                 onChange={e => setFile(e.target.files[0])}
                 style={{flex:1}} />
          <button onClick={handleAnalyze} disabled={!file || analyzing}
                  style={{whiteSpace:'nowrap'}}>
            {analyzing ? 'Analyzing...' : '🔍 Analyze'}
          </button>
        </div>
      </div>

      {/* Strategy */}
      {strategy && (
        <div className="card">
          <p style={{fontWeight:600, marginBottom:'0.75rem'}}>
            LLM Strategy — {summary.shape.rows} rows × {summary.shape.cols} cols
          </p>

          <div style={{display:'grid', gridTemplateColumns:'1fr 1fr', gap:'0.5rem',
                       marginBottom:'1rem', fontSize:'0.85rem'}}>
            <div><span style={{color:'#64748b'}}>Target: </span>
                 <strong>{strategy.target}</strong></div>
            <div><span style={{color:'#64748b'}}>Problem: </span>
                 <strong style={{color: strategy.problem === 'classification'
                   ? '#4ade80' : '#60a5fa'}}>{strategy.problem}</strong></div>
            <div><span style={{color:'#64748b'}}>Drop: </span>
                 {strategy.drop?.join(', ') || 'none'}</div>
            <div><span style={{color:'#64748b'}}>Encode: </span>
                 {strategy.encode?.join(', ') || 'none'}</div>
            <div><span style={{color:'#64748b'}}>Scale: </span>
                 {strategy.scale?.join(', ') || 'none'}</div>
          </div>

          <p style={{fontSize:'0.8rem', color:'#94a3b8', fontStyle:'italic',
                     marginBottom:'1rem'}}>
            "{strategy.reasoning}"
          </p>

          <button onClick={handleRun} disabled={running}>
            {running ? 'Training...' : '▶ Train Model'}
          </button>
        </div>
      )}

      {/* Live task status */}
      {Object.keys(statuses).length > 0 && (
        <div className="card">
          <p style={{fontWeight:600, marginBottom:'0.75rem'}}>Pipeline Execution</p>
          {['preprocess', 'train', 'evaluate'].map(task => (
            <div className="task-row" key={task}>
              <span>{task}</span>
              <span className={`badge ${statuses[task] || 'PENDING'}`}>
                {statuses[task] || 'PENDING'}
              </span>
            </div>
          ))}
        </div>
      )}

      {/* Results */}
      {results?.evaluate && (
        <div className="card">
          <p style={{fontWeight:600, marginBottom:'1rem'}}>Results</p>

          {/* Metrics */}
          <div style={{display:'grid', gridTemplateColumns:'repeat(auto-fit, minmax(120px, 1fr))',
                       gap:'0.75rem', marginBottom:'1.25rem'}}>
            {Object.entries(results.evaluate.metrics)
              .filter(([k]) => k !== 'confusion_matrix')
              .map(([k, v]) => (
                <div key={k} style={{background:'#0f1117', borderRadius:'8px',
                                     padding:'0.75rem', textAlign:'center'}}>
                  <div style={{fontSize:'1.4rem', fontWeight:700,
                               color:'#7c6bff'}}>{v}</div>
                  <div style={{fontSize:'0.75rem', color:'#64748b',
                               marginTop:'0.25rem'}}>{k}</div>
                </div>
              ))}
          </div>

          {/* Feature importance */}
          <p style={{fontWeight:600, marginBottom:'0.75rem', fontSize:'0.9rem'}}>
            Feature Importance
          </p>
          {Object.entries(results.evaluate.feature_importance)
            .slice(0, 8)
            .map(([feat, imp]) => (
              <div key={feat} style={{marginBottom:'0.4rem'}}>
                <div style={{display:'flex', justifyContent:'space-between',
                             fontSize:'0.8rem', marginBottom:'0.2rem'}}>
                  <span>{feat}</span>
                  <span style={{color:'#94a3b8'}}>{imp}</span>
                </div>
                <div style={{background:'#2d3148', borderRadius:'4px', height:'6px'}}>
                  <div style={{background:'#7c6bff', borderRadius:'4px',
                               height:'100%', width:`${imp * 100}%`}} />
                </div>
              </div>
            ))}
        </div>
      )}
    </div>
  )
}
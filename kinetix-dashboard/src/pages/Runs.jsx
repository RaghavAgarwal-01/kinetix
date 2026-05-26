import { useState, useEffect, useRef } from 'react'
import { getPipelines, getPipeline, runPipeline, getRunStatus } from '../api'

export default function Runs() {
  const [pipelines, setPipelines]     = useState([])
  const [selected, setSelected]       = useState('')
  const [runId, setRunId]             = useState(null)
  const [statuses, setStatuses]       = useState({})
  const [running, setRunning]         = useState(false)
  const [expectedCount, setExpected]  = useState(0)
  const pollRef = useRef(null)

  useEffect(() => {
    getPipelines().then(r => {
      setPipelines(r.data.pipelines)
      if (r.data.pipelines.length > 0) setSelected(r.data.pipelines[0])
    })
  }, [])

  useEffect(() => {
    if (!runId || expectedCount === 0) return

    pollRef.current = setInterval(async () => {
      try {
        const r = await getRunStatus(runId)
        const tasks = r.data.tasks
        setStatuses(tasks)

        const values = Object.values(tasks)
        const allReported = values.length >= expectedCount
        const allDone = allReported &&
                        values.every(s => s === 'SUCCESS' || s === 'FAILED')

        if (allDone) {
          clearInterval(pollRef.current)
          setRunning(false)
        }
      } catch(e) {
        console.error('Poll error:', e)
      }
    }, 500)

    return () => clearInterval(pollRef.current)
  }, [runId, expectedCount])

  async function handleRun() {
    setRunning(true)
    setStatuses({})

    // Fetch task count first
    const pipelineInfo = await getPipeline(selected)
    setExpected(pipelineInfo.data.tasks.length)

    const r = await runPipeline(selected, {})
    setRunId(r.data.run_id)
  }

  return (
    <div className="page">
      <h1>Pipeline Runs</h1>

      <div className="card">
        <div style={{display:'flex', gap:'1rem', alignItems:'center'}}>
          <select value={selected} onChange={e => setSelected(e.target.value)}
                  style={{flex:1}}>
            {pipelines.map(p => <option key={p}>{p}</option>)}
          </select>
          <button onClick={handleRun} disabled={running || !selected}
                  style={{whiteSpace:'nowrap'}}>
            {running ? 'Running...' : '▶ Run Pipeline'}
          </button>
        </div>
      </div>

      {runId && (
        <div className="card">
          <p style={{fontSize:'0.8rem', color:'#64748b', marginBottom:'1rem'}}>
            run_id: {runId}
          </p>
          {Object.entries(statuses).length === 0
            ? <p style={{color:'#64748b'}}>Waiting for tasks...</p>
            : Object.entries(statuses).map(([task, status]) => (
                <div className="task-row" key={task}>
                  <span>{task}</span>
                  <span className={`badge ${status}`}>{status}</span>
                </div>
              ))
          }
        </div>
      )}
    </div>
  )
}
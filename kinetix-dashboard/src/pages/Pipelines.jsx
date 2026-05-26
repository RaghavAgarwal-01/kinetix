import { useEffect, useState } from 'react'
import { getPipelines } from '../api'

export default function Pipelines() {
  const [pipelines, setPipelines] = useState([])

  useEffect(() => {
    getPipelines().then(r => setPipelines(r.data.pipelines))
  }, [])

  return (
    <div className="page">
      <h1>Registered Pipelines</h1>
      {pipelines.length === 0
        ? <p style={{color:'#64748b'}}>No pipelines registered yet.</p>
        : pipelines.map(name => (
            <div className="card" key={name}>
              <strong>{name}</strong>
            </div>
          ))
      }
    </div>
  )
}
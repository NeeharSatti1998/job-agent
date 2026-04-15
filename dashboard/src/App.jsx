import { useState, useEffect } from "react"
import "./App.css"

function App() {
  const [pipelineStatus, setPipelineStatus] = useState("idle")
  const [currentAgent, setCurrentAgent] = useState("")
  const [currentScore, setCurrentScore] = useState(null)
  const [iterations, setIterations] = useState(0)
  const [applications, setApplications] = useState([])
  const [isRunning, setIsRunning] = useState(false)

  useEffect(() => {
    fetchApplications()
  }, [])

  useEffect(() => {
    const ws = new WebSocket("ws://localhost:8000/ws/pipeline")

    ws.onopen = () => console.log("[WS] connected")

    ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    setCurrentAgent(data.agent || "")
    setPipelineStatus(data.status || "running")
    setCurrentScore(data.score)
    setIterations(data.iterations || 0)

    if (data.status === "done" || data.status === "retrying") {
      setIsRunning(false)
      setPipelineStatus("completed")  // ← add this
      fetchApplications()
    }
  }

    ws.onclose = () => console.log("[WS] disconnected")
    return () => ws.close()
  }, [])

  async function fetchApplications() {
    const response = await fetch("http://localhost:8000/applications")
    const data = await response.json()
    setApplications(data)
  }

  async function runPipeline() {
    setIsRunning(true)
    setPipelineStatus("starting...")
    setCurrentAgent("")
    setCurrentScore(null)
    setIterations(0)
    await fetch("http://localhost:8000/run", { method: "POST" })
  }

  return (
    <div className="dashboard">
      <div className="header">
        <h1>Job Agent Dashboard</h1>
        <button
          onClick={runPipeline}
          disabled={isRunning}
          className={isRunning ? "btn-disabled" : "btn-run"}
        >
          {isRunning ? "Running..." : "Run Pipeline"}
        </button>
      </div>

      {(isRunning || currentAgent) && (
    <div className="status-panel">
      <div style={{display:"flex", justifyContent:"space-between", alignItems:"center", marginBottom:"1rem"}}>
        <h2>Live Status</h2>
        {!isRunning && (
          <button onClick={() => setCurrentAgent("")} className="btn-run" style={{padding:"6px 14px", fontSize:"12px"}}>
            Clear
          </button>
        )}
      </div>
      <div className="status-grid">
        <div className="stat">
          <span className="stat-label">Current agent</span>
          <span className="stat-value">{currentAgent || "starting"}</span>
        </div>
        <div className="stat">
          <span className="stat-label">Status</span>
          <span className="stat-value">{pipelineStatus}</span>
        </div>
        <div className="stat">
          <span className="stat-label">Score</span>
          <span className="stat-value">{currentScore ?? "—"}</span>
        </div>
        <div className="stat">
          <span className="stat-label">Iterations</span>
          <span className="stat-value">{iterations}</span>
        </div>
      </div>
    </div>
  )}

      <div className="history">
        <h2>Application History</h2>
        <table>
          <thead>
            <tr>
              <th>Job Title</th>
              <th>Company</th>
              <th>Score</th>
              <th>Iterations</th>
              <th>Date</th>
            </tr>
          </thead>
          <tbody>
            {applications.map(app => (
              <tr key={app.id}>
                <td>{app.job_title}</td>
                <td>{app.company}</td>
                <td className={app.critic_score >= 7 ? "score-good" : "score-ok"}>
                  {app.critic_score}
                </td>
                <td>{app.iteration_count}</td>
                <td>{new Date(app.created_at).toLocaleDateString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default App
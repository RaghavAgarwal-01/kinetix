import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import Pipelines from './pages/Pipelines'
import Runs from './pages/Runs'
import Generate from './pages/Generate'
import AutoML from './pages/AutoML'
export default function App() {
  return (
    <BrowserRouter>
      <nav>
        <span className="logo">⚡ Kinetix</span>
        <NavLink to="/"          end>Pipelines</NavLink>
        <NavLink to="/runs"          >Runs</NavLink>
        <NavLink to="/generate"      >Generate</NavLink>
      </nav>
      <Routes>
        <Route path="/automl" element={<AutoML />} />
        <Route path="/"         element={<Pipelines />} />
        <Route path="/runs"     element={<Runs />} />
        <Route path="/generate" element={<Generate />} />
      </Routes>
    </BrowserRouter>
  )
}


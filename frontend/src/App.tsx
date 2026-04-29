import { Route, Routes } from 'react-router'
import { NowView } from './views/NowView'

export default function App() {
  return (
    <main className="app-shell">
      <Routes>
        <Route path="/" element={<NowView />} />
      </Routes>
    </main>
  )
}

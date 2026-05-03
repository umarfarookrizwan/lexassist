import { BrowserRouter, Routes, Route, useLocation } from 'react-router-dom'
import { AnimatePresence } from 'framer-motion'
import ChatApp from './pages/ChatApp'
import LandingPage from './pages/LandingPage'
import AuthPage from './pages/AuthPage'
import CaseSearchPage from './pages/CaseSearchPage'
import LawComparePage from './pages/LawComparePage'
import EncyclopediaPage from './pages/EncyclopediaPage'

function AnimatedRoutes() {
  const location = useLocation()

  return (
    <AnimatePresence mode="wait">
      <Routes location={location} key={location.pathname}>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<AuthPage />} />
        <Route path="/chat" element={<ChatApp />} />
        <Route path="/cases" element={<CaseSearchPage />} />
        <Route path="/compare" element={<LawComparePage />} />
        <Route path="/encyclopedia" element={<EncyclopediaPage />} />
      </Routes>
    </AnimatePresence>
  )
}

function App() {
  return (
    <BrowserRouter>
      <AnimatedRoutes />
    </BrowserRouter>
  )
}

export default App


import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Routes, Route } from 'react-router-dom'

import './index.css'
import './auth.css'
import 'maplibre-gl/dist/maplibre-gl.css'
import NavBar from './components/NavBar'
import LoginPage from './pages/LoginPage'
import WorldMapPage from './pages/WorldMapPage'

const queryClient = new QueryClient()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <NavBar />
        <Routes>
          <Route path="/" element={<WorldMapPage />} />
          <Route path="/login" element={<LoginPage key="login" />} />
          <Route path="/register" element={<LoginPage key="register" register />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
)
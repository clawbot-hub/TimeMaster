import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import DayView from './components/calendar/DayView'
import WeekView from './components/calendar/WeekView'
import TaskForm from './components/tasks/TaskForm'
import ProjectForm from './components/tasks/ProjectForm'
import ProjectDashboard from './components/dashboard/ProjectDashboard'
import EndOfDayPage from './components/completions/EndOfDayPage'
import { today, currentWeekStart } from './utils/dateUtils'

function App() {
  return (
    <BrowserRouter>
      <Toaster position="top-right" />
      <Routes>
        <Route path="/" element={<Navigate to="/schedule/day" replace />} />
        <Route path="/schedule/day" element={<DayView />} />
        <Route path="/schedule/week" element={<WeekView />} />
        <Route path="/tasks/new" element={<TaskForm />} />
        <Route path="/projects/new" element={<ProjectForm />} />
        <Route path="/projects/:id" element={<ProjectDashboard projectId={0} />} />
        <Route path="/completions" element={<EndOfDayPage />} />
      </Routes>
    </BrowserRouter>
  )
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)

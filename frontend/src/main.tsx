import React from 'react'
import ReactDOM from 'react-dom/client'
import {
  BrowserRouter,
  Link,
  Navigate,
  Route,
  Routes,
  useNavigate,
  useParams,
} from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import './index.css'
import DayView from './components/calendar/DayView'
import WeekView from './components/calendar/WeekView'
import TaskForm from './components/tasks/TaskForm'
import ProjectForm from './components/tasks/ProjectForm'
import ProjectDashboard from './components/dashboard/ProjectDashboard'
import EndOfDayPage from './components/completions/EndOfDayPage'
import { today } from './utils/dateUtils'

// Wrapper: reads :id from URL and passes to ProjectDashboard
function ProjectDetailPage() {
  const { id } = useParams<{ id: string }>()
  return <ProjectDashboard projectId={Number(id)} />
}

// Wrapper: redirect to day view after task creation
function TaskFormPage() {
  const navigate = useNavigate()
  return (
    <div className="p-6">
      <TaskForm
        onSuccess={(_, date) => navigate(`/schedule/day?date=${date}`)}
        onCancel={() => navigate(-1)}
      />
    </div>
  )
}

// Wrapper: redirect to project page after creation
function ProjectFormPage() {
  const navigate = useNavigate()
  return (
    <div className="p-6">
      <ProjectForm
        onSuccess={(id) => navigate(`/projects/${id}`)}
        onCancel={() => navigate(-1)}
      />
    </div>
  )
}

// Thin nav bar
function NavBar() {
  return (
    <nav className="bg-white border-b border-gray-200 px-4 py-2 flex items-center gap-6 shadow-sm">
      <span className="font-bold text-blue-600 text-lg">TimeMaster</span>
      <Link to="/schedule/day" className="text-sm text-gray-600 hover:text-blue-600">Day</Link>
      <Link to="/schedule/week" className="text-sm text-gray-600 hover:text-blue-600">Week</Link>
      <Link to="/tasks/new" className="text-sm text-gray-600 hover:text-blue-600">+ Task</Link>
      <Link to="/projects/new" className="text-sm text-gray-600 hover:text-blue-600">+ Project</Link>
      <Link to="/completions" className="text-sm text-gray-600 hover:text-blue-600">End of Day</Link>
    </nav>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Toaster position="top-right" />
      <NavBar />
      <main>
        <Routes>
          <Route path="/" element={<Navigate to="/schedule/day" replace />} />
          <Route path="/schedule/day" element={<DayView />} />
          <Route path="/schedule/week" element={<WeekView />} />
          <Route path="/tasks/new" element={<TaskFormPage />} />
          <Route path="/projects/new" element={<ProjectFormPage />} />
          <Route path="/projects/:id" element={<ProjectDetailPage />} />
          <Route path="/completions" element={<EndOfDayPage />} />
        </Routes>
      </main>
    </BrowserRouter>
  )
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)

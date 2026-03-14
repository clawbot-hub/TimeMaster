import React, { useState } from 'react'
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
import toast from 'react-hot-toast'
import './index.css'
import WeekView from './components/calendar/WeekView'
import TaskForm from './components/tasks/TaskForm'
import ProjectForm from './components/tasks/ProjectForm'
import ProjectDashboard from './components/dashboard/ProjectDashboard'
import EndOfDayPage from './components/completions/EndOfDayPage'
import ProjectListPage from './components/projects/ProjectListPage'
import { scheduleApi } from './api/schedule'
import { projectsApi } from './api/projects'

function WeekViewPage() {
  return <WeekView />
}

// Wrapper: reads :id from URL and passes to ProjectDashboard
function ProjectDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  return <ProjectDashboard projectId={Number(id)} onEdit={() => navigate(`/projects/${id}/edit`)} />
}

// Wrapper: load project data then show pre-filled edit form
function ProjectEditPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [initialValues, setInitialValues] = React.useState<React.ComponentProps<typeof ProjectForm>['initialValues']>()
  const [loading, setLoading] = React.useState(true)

  React.useEffect(() => {
    projectsApi.get(Number(id)).then((res) => {
      const p = res.data
      setInitialValues({
        title: p.title,
        description: p.description ?? '',
        total_hours: p.total_hours,
        deadline: p.deadline,
        daily_budget_minutes: p.daily_budget_minutes,
        time_category: p.time_category,
      })
      setLoading(false)
    })
  }, [id])

  if (loading) return <div className="p-6 text-gray-500">Loading…</div>
  return (
    <div className="p-6">
      <ProjectForm
        projectId={Number(id)}
        initialValues={initialValues}
        onSuccess={() => navigate(`/projects/${id}`)}
        onCancel={() => navigate(`/projects/${id}`)}
      />
    </div>
  )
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

// Reschedule All button
function RescheduleButton() {
  const [loading, setLoading] = useState(false)

  async function handleClick() {
    setLoading(true)
    try {
      const res = await scheduleApi.reschedule()
      const { rescheduled_count, unplaceable } = res.data
      if (unplaceable.length > 0) {
        toast(`Rescheduled ${rescheduled_count} slots, ${unplaceable.length} unplaceable`, { icon: '⚠️' })
      } else {
        toast.success(`Rescheduled ${rescheduled_count} slots`)
      }
    } catch {
      toast.error('Reschedule failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <button
      onClick={handleClick}
      disabled={loading}
      className="ml-auto text-sm text-gray-600 hover:text-blue-600 disabled:opacity-50"
    >
      {loading ? 'Scheduling…' : 'Reschedule All'}
    </button>
  )
}

// Nav bar
function NavBar() {
  return (
    <nav className="bg-white border-b border-gray-200 px-4 py-2 flex items-center gap-6 shadow-sm">
      <span className="font-bold text-blue-600 text-lg">TimeMaster</span>
      <Link to="/schedule/week" className="text-sm text-gray-600 hover:text-blue-600">Schedule</Link>
      <Link to="/projects" className="text-sm text-gray-600 hover:text-blue-600">Projects</Link>
      <Link to="/tasks/new" className="text-sm text-gray-600 hover:text-blue-600">+ Task</Link>
      <Link to="/projects/new" className="text-sm text-gray-600 hover:text-blue-600">+ Project</Link>
      <Link to="/completions" className="text-sm text-gray-600 hover:text-blue-600">End of Day</Link>
      <RescheduleButton />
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
          <Route path="/" element={<Navigate to="/schedule/week" replace />} />
          <Route path="/schedule/week" element={<WeekViewPage />} />
          <Route path="/tasks/new" element={<TaskFormPage />} />
          <Route path="/projects" element={<ProjectListPage />} />
          <Route path="/projects/new" element={<ProjectFormPage />} />
          <Route path="/projects/:id" element={<ProjectDetailPage />} />
          <Route path="/projects/:id/edit" element={<ProjectEditPage />} />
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

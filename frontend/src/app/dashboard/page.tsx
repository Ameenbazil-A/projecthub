"use client";
import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import {
  getProjects, createProject, deleteProject,
  getTasks, createTask, updateTaskStatus, deleteTask,
  getUsers
} from "@/lib/api";

/* ── Types ──────────────────────────────────────────────────────────────── */
interface Project { id: number; name: string; description?: string; created_by: number }
interface Task {
  id: number; title: string; status: string;
  project_id: number; assigned_to?: number;
  project?: { name: string }; assignee?: { name: string; email: string }
  due_date?: string
}
interface User { id: number; name: string; email: string; role: string }

const STATUS_COLORS: Record<string, string> = {
  todo: "bg-gray-100 text-gray-700",
  in_progress: "bg-blue-100 text-blue-700",
  review: "bg-yellow-100 text-yellow-700",
  done: "bg-green-100 text-green-700",
};
const STATUS_LABELS: Record<string, string> = {
  todo: "To Do", in_progress: "In Progress", review: "Review", done: "Done"
};

/* ── Dashboard ──────────────────────────────────────────────────────────── */
export default function Dashboard() {
  const router = useRouter();

  const [projects, setProjects] = useState<Project[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [selectedProject, setSelectedProject] = useState<number | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [loading, setLoading] = useState(true);

  // Modal state
  const [showProjectModal, setShowProjectModal] = useState(false);
  const [showTaskModal, setShowTaskModal] = useState(false);
  const [newProject, setNewProject] = useState({ name: "", description: "" });
  const [newTask, setNewTask] = useState({
    title: "", description: "", project_id: 0, assigned_to: 0, status: "todo", due_date: ""
  });

  const logout = () => {
    localStorage.removeItem("token");
    router.push("/login");
  };

  const load = useCallback(async () => {
    if (!localStorage.getItem("token")) { router.push("/login"); return; }
    setLoading(true);
    try {
      const [pRes, tRes, uRes] = await Promise.all([
        getProjects(),
        getTasks({ project_id: selectedProject || undefined, status: statusFilter || undefined }),
        getUsers(),
      ]);
      setProjects(pRes.data.items);
      setTasks(tRes.data.items);
      setUsers(uRes.data.items);
    } catch {
      router.push("/login");
    } finally {
      setLoading(false);
    }
  }, [selectedProject, statusFilter, router]);

  useEffect(() => { load(); }, [load]);

  /* ── Handlers ─────────────────────────────────────────────────────────── */
  async function handleCreateProject() {
    if (!newProject.name.trim()) return;
    await createProject(newProject);
    setNewProject({ name: "", description: "" });
    setShowProjectModal(false);
    load();
  }

  async function handleDeleteProject(id: number) {
    if (!confirm("Delete this project? All its tasks will be removed.")) return;
    await deleteProject(id);
    if (selectedProject === id) setSelectedProject(null);
    load();
  }

  async function handleCreateTask() {
    if (!newTask.title.trim() || !newTask.project_id) return;
    await createTask({
      ...newTask,
      assigned_to: newTask.assigned_to || undefined,
      due_date: newTask.due_date || undefined,
    });
    setNewTask({ title: "", description: "", project_id: 0, assigned_to: 0, status: "todo", due_date: "" });
    setShowTaskModal(false);
    load();
  }

  async function handleStatusChange(taskId: number, status: string) {
    await updateTaskStatus(taskId, status);
    load();
  }

  async function handleDeleteTask(id: number) {
    if (!confirm("Delete this task?")) return;
    await deleteTask(id);
    load();
  }

  /* ── Render ───────────────────────────────────────────────────────────── */
  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between">
        <h1 className="text-xl font-bold text-indigo-700">ProjectHub</h1>
        <button onClick={logout} className="text-sm text-gray-500 hover:text-red-500 transition">
          Sign out
        </button>
      </header>

      <div className="max-w-7xl mx-auto p-6 flex gap-6">
        {/* Sidebar – Projects */}
        <aside className="w-64 flex-shrink-0">
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-semibold text-gray-800">Projects</h2>
              <button
                onClick={() => setShowProjectModal(true)}
                className="text-xs bg-indigo-600 hover:bg-indigo-700 text-white px-2 py-1 rounded-md"
              >+ New</button>
            </div>

            <ul className="space-y-1">
              <li>
                <button
                  onClick={() => setSelectedProject(null)}
                  className={`w-full text-left text-sm px-3 py-2 rounded-lg transition ${!selectedProject ? "bg-indigo-50 text-indigo-700 font-medium" : "hover:bg-gray-50 text-gray-700"}`}
                >
                  All Projects
                </button>
              </li>
              {projects.map(p => (
                <li key={p.id} className="group flex items-center">
                  <button
                    onClick={() => setSelectedProject(p.id)}
                    className={`flex-1 text-left text-sm px-3 py-2 rounded-lg transition truncate ${selectedProject === p.id ? "bg-indigo-50 text-indigo-700 font-medium" : "hover:bg-gray-50 text-gray-700"}`}
                  >
                    {p.name}
                  </button>
                  <button
                    onClick={() => handleDeleteProject(p.id)}
                    className="hidden group-hover:block text-xs text-red-400 hover:text-red-600 px-1"
                    title="Delete project"
                  >✕</button>
                </li>
              ))}
            </ul>
          </div>
        </aside>

        {/* Main – Tasks */}
        <main className="flex-1">
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-5">
            {/* Task header */}
            <div className="flex items-center justify-between mb-5">
              <h2 className="font-semibold text-gray-800">
                Tasks {selectedProject && <span className="text-gray-400 font-normal">— {projects.find(p => p.id === selectedProject)?.name}</span>}
              </h2>
              <div className="flex gap-2">
                <select
                  value={statusFilter}
                  onChange={e => setStatusFilter(e.target.value)}
                  className="text-sm border border-gray-300 rounded-lg px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                >
                  <option value="">All statuses</option>
                  {Object.entries(STATUS_LABELS).map(([v, l]) => (
                    <option key={v} value={v}>{l}</option>
                  ))}
                </select>
                <button
                  onClick={() => setShowTaskModal(true)}
                  className="text-sm bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-1.5 rounded-lg"
                >+ New Task</button>
              </div>
            </div>

            {/* Task list */}
            {loading ? (
              <div className="text-center text-gray-400 py-12">Loading…</div>
            ) : tasks.length === 0 ? (
              <div className="text-center text-gray-400 py-12">No tasks found</div>
            ) : (
              <div className="space-y-3">
                {tasks.map(task => (
                  <div key={task.id} className="flex items-center gap-4 border border-gray-100 rounded-lg px-4 py-3 hover:bg-gray-50 group">
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-gray-800 text-sm truncate">{task.title}</p>
                      <p className="text-xs text-gray-400 mt-0.5">
                        {task.project?.name} {task.assignee && `· ${task.assignee.name}`}
                        {task.due_date && ` · Due ${new Date(task.due_date).toLocaleDateString()}`}
                      </p>
                    </div>
                    <select
                      value={task.status}
                      onChange={e => handleStatusChange(task.id, e.target.value)}
                      className={`text-xs font-medium px-2 py-1 rounded-full border-0 cursor-pointer ${STATUS_COLORS[task.status]}`}
                    >
                      {Object.entries(STATUS_LABELS).map(([v, l]) => (
                        <option key={v} value={v}>{l}</option>
                      ))}
                    </select>
                    <button
                      onClick={() => handleDeleteTask(task.id)}
                      className="hidden group-hover:block text-xs text-red-400 hover:text-red-600"
                    >✕</button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </main>
      </div>

      {/* ── Create Project Modal ──────────────────────────────────────────── */}
      {showProjectModal && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl shadow-xl p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold mb-4">New Project</h3>
            <div className="space-y-3">
              <input
                placeholder="Project name *"
                value={newProject.name}
                onChange={e => setNewProject(p => ({ ...p, name: e.target.value }))}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
              <textarea
                placeholder="Description (optional)"
                value={newProject.description}
                onChange={e => setNewProject(p => ({ ...p, description: e.target.value }))}
                rows={3}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none"
              />
            </div>
            <div className="flex gap-3 mt-5">
              <button onClick={() => setShowProjectModal(false)} className="flex-1 text-sm border border-gray-300 rounded-lg py-2 hover:bg-gray-50">Cancel</button>
              <button onClick={handleCreateProject} className="flex-1 text-sm bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg py-2">Create</button>
            </div>
          </div>
        </div>
      )}

      {/* ── Create Task Modal ─────────────────────────────────────────────── */}
      {showTaskModal && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl shadow-xl p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold mb-4">New Task</h3>
            <div className="space-y-3">
              <input
                placeholder="Task title *"
                value={newTask.title}
                onChange={e => setNewTask(t => ({ ...t, title: e.target.value }))}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
              <textarea
                placeholder="Description (optional)"
                value={newTask.description}
                onChange={e => setNewTask(t => ({ ...t, description: e.target.value }))}
                rows={2}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none"
              />
              <select
                value={newTask.project_id}
                onChange={e => setNewTask(t => ({ ...t, project_id: +e.target.value }))}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value={0}>Select project *</option>
                {projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
              <select
                value={newTask.assigned_to}
                onChange={e => setNewTask(t => ({ ...t, assigned_to: +e.target.value }))}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value={0}>Assign to (optional)</option>
                {users.map(u => <option key={u.id} value={u.id}>{u.name} ({u.role})</option>)}
              </select>
              <select
                value={newTask.status}
                onChange={e => setNewTask(t => ({ ...t, status: e.target.value }))}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                {Object.entries(STATUS_LABELS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
              <input
                type="date"
                value={newTask.due_date}
                onChange={e => setNewTask(t => ({ ...t, due_date: e.target.value }))}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <div className="flex gap-3 mt-5">
              <button onClick={() => setShowTaskModal(false)} className="flex-1 text-sm border border-gray-300 rounded-lg py-2 hover:bg-gray-50">Cancel</button>
              <button onClick={handleCreateTask} className="flex-1 text-sm bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg py-2">Create Task</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

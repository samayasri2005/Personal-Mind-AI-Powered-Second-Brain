import { useState, useEffect } from 'react';
import { api, Task } from '@/lib/api';
import { TaskTable } from '@/components/tasks/TaskTable';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Calendar, Clock, AlertTriangle, CheckCircle, Plus,
  Lightbulb, TrendingUp, Target, Sparkles, Brain, CheckSquare
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { motion } from 'framer-motion';
import { toast } from '@/hooks/use-toast';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
  DialogFooter,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

// ─── Types ────────────────────────────────────────────────────────────────────

interface Insight {
  id: string;
  type: 'reflection' | 'suggestion' | 'pattern' | 'achievement';
  title: string;
  content: string;
  date: string;
  icon: any;
}

const taskTabs = [
  { key: 'today', label: 'Today', icon: Calendar },
  { key: 'upcoming', label: 'Upcoming', icon: Clock },
  { key: 'overdue', label: 'Overdue', icon: AlertTriangle },
  { key: 'done', label: 'Done', icon: CheckCircle },
] as const;

const insightIconMap = {
  reflection: Brain,
  suggestion: Lightbulb,
  pattern: TrendingUp,
  achievement: Target,
};

const insightColors: Record<string, string> = {
  reflection: 'from-blue-500 to-cyan-500',
  suggestion: 'from-purple-500 to-pink-500',
  pattern: 'from-orange-500 to-yellow-500',
  achievement: 'from-green-500 to-emerald-500',
};

// ─── Component ────────────────────────────────────────────────────────────────

export default function Tasks() {
  // Tasks state
  const [tasks, setTasks] = useState<Task[]>([]);
  const [tasksLoading, setTasksLoading] = useState(true);
  const [activeTaskTab, setActiveTaskTab] = useState<Task['category']>('today');

  // Insights state
  const [insights, setInsights] = useState<Insight[]>([]);
  const [insightsLoading, setInsightsLoading] = useState(true);

  // Top-level page tab
  const [pageTab, setPageTab] = useState<'tasks' | 'insights'>('tasks');

  // New task form state
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);
  const [newTaskTitle, setNewTaskTitle] = useState('');
  const [newTaskDueDate, setNewTaskDueDate] = useState('');
  const [isCreating, setIsCreating] = useState(false);

  // ── Fetch tasks ──────────────────────────────────────────────────────────
  useEffect(() => {
    api.getTasks()
      .then(setTasks)
      .catch((e) => console.error('Failed to fetch tasks:', e))
      .finally(() => setTasksLoading(false));
  }, []);

  // ── Fetch insights ───────────────────────────────────────────────────────
  useEffect(() => {
    api.getInsights()
      .then((data: any[]) =>
        setInsights(
          data.map((ins) => ({
            ...ins,
            icon: insightIconMap[ins.type as keyof typeof insightIconMap] || Sparkles,
          }))
        )
      )
      .catch(() => setInsights([]))
      .finally(() => setInsightsLoading(false));
  }, []);

  // ── Toggle task ──────────────────────────────────────────────────────────
  const handleToggle = async (id: string) => {
    const task = tasks.find((t) => t.id === id);
    if (!task) return;

    const newStatus = task.status === 'completed' ? 'pending' : 'completed';
    const newCategory = newStatus === 'completed' ? 'done' : 'today';

    try {
      await api.updateTask(id, { status: newStatus, category: newCategory });
      setTasks((prev) =>
        prev.map((t) => (t.id === id ? { ...t, status: newStatus, category: newCategory } : t))
      );
      toast({ title: newStatus === 'completed' ? 'Task completed!' : 'Task reopened', description: task.title });
    } catch {
      toast({ title: 'Failed to update task', variant: 'destructive' });
    }
  };

  const filteredTasks = tasks.filter((t) => t.category === activeTaskTab);
  const taskCounts = {
    today: tasks.filter((t) => t.category === 'today').length,
    upcoming: tasks.filter((t) => t.category === 'upcoming').length,
    overdue: tasks.filter((t) => t.category === 'overdue').length,
    done: tasks.filter((t) => t.category === 'done').length,
  };

  const handleAddTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTaskTitle.trim()) return;

    setIsCreating(true);
    try {
      const newTask = await api.createTask(newTaskTitle, newTaskDueDate || undefined);
      setTasks((prev) => [newTask, ...prev]);
      setIsCreateDialogOpen(false);
      setNewTaskTitle('');
      setNewTaskDueDate('');
      toast({ title: 'Task created', description: newTask.title });
    } catch (error) {
      toast({ title: 'Failed to create task', variant: 'destructive' });
    } finally {
      setIsCreating(false);
    }
  };

  return (
    <div className="p-8 max-w-5xl mx-auto">
      {/* Page Header */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8"
      >
        <div>
          <h1 className="text-3xl font-bold text-foreground">Focus Center</h1>
          <p className="text-muted-foreground mt-1">
            {pageTab === 'tasks' ? 'Manage your priorities and cross-reference research tasks' : 'Deep conceptual synthesis learned from your knowledge base'}
          </p>
        </div>
        {pageTab === 'tasks' && (
          <Dialog open={isCreateDialogOpen} onOpenChange={setIsCreateDialogOpen}>
            <DialogTrigger asChild>
              <Button className="gradient-primary border-0">
                <Plus className="w-4 h-4 mr-2" />
                Add Task
              </Button>
            </DialogTrigger>
            <DialogContent className="sm:max-w-[425px]">
              <DialogHeader>
                <DialogTitle>Create New Task</DialogTitle>
              </DialogHeader>
              <form onSubmit={handleAddTask} className="space-y-4 py-4">
                <div className="space-y-2">
                  <Label htmlFor="title">Task Title</Label>
                  <Input
                    id="title"
                    placeholder="What needs to be done?"
                    value={newTaskTitle}
                    onChange={(e) => setNewTaskTitle(e.target.value)}
                    required
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="due_date">Due Date (Optional)</Label>
                  <Input
                    id="due_date"
                    type="datetime-local"
                    value={newTaskDueDate}
                    onChange={(e) => setNewTaskDueDate(e.target.value)}
                  />
                </div>
                <DialogFooter className="pt-4">
                  <Button type="button" variant="outline" onClick={() => setIsCreateDialogOpen(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" className="gradient-primary border-0" disabled={isCreating}>
                    {isCreating ? 'Creating...' : 'Create Task'}
                  </Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>
        )}
      </motion.div>

      {/* Top-level Tabs: Tasks | Insights */}
      <Tabs value={pageTab} onValueChange={(v) => setPageTab(v as 'tasks' | 'insights')}>
        <TabsList className="mb-6 bg-secondary/50 p-1 w-full sm:w-auto">
          <TabsTrigger value="tasks" className="data-[state=active]:bg-card data-[state=active]:shadow-sm flex items-center gap-2">
            <CheckSquare className="w-4 h-4" />
            Tasks
          </TabsTrigger>
          <TabsTrigger value="insights" className="data-[state=active]:bg-card data-[state=active]:shadow-sm flex items-center gap-2">
            <Sparkles className="w-4 h-4" />
            AI Insights
          </TabsTrigger>
        </TabsList>

        {/* ── TASKS TAB ────────────────────────────────────────────────────── */}
        <TabsContent value="tasks">
          {/* Task stat cards */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="grid grid-cols-4 gap-4 mb-8"
          >
            {taskTabs.map((tab) => {
              const Icon = tab.icon;
              const count = taskCounts[tab.key];
              const isActive = activeTaskTab === tab.key;
              return (
                <button
                  key={tab.key}
                  onClick={() => setActiveTaskTab(tab.key)}
                  className={`glass-card rounded-xl p-4 text-left transition-all ${isActive ? 'ring-2 ring-primary' : 'hover:shadow-card'}`}
                >
                  <div className="flex items-center gap-2 mb-2">
                    <Icon className={`w-4 h-4 ${tab.key === 'overdue' ? 'text-destructive' : tab.key === 'done' ? 'text-success' : 'text-primary'}`} />
                    <span className="text-xs font-medium text-muted-foreground">{tab.label}</span>
                  </div>
                  <p className="text-2xl font-semibold text-foreground">{count}</p>
                </button>
              );
            })}
          </motion.div>

          {/* Task sub-tabs */}
          <Tabs value={activeTaskTab} onValueChange={(v) => setActiveTaskTab(v as Task['category'])}>
            <TabsList className="mb-6 bg-secondary/50 p-1">
              {taskTabs.map((tab) => (
                <TabsTrigger key={tab.key} value={tab.key} className="data-[state=active]:bg-card data-[state=active]:shadow-sm">
                  <tab.icon className="w-4 h-4 mr-2" />
                  {tab.label}
                </TabsTrigger>
              ))}
            </TabsList>
            {taskTabs.map((tab) => (
              <TabsContent key={tab.key} value={tab.key}>
                {tasksLoading ? (
                  <div className="space-y-3">
                    {[...Array(3)].map((_, i) => <div key={i} className="h-20 bg-muted rounded-xl animate-pulse" />)}
                  </div>
                ) : (
                  <TaskTable tasks={filteredTasks} onToggle={handleToggle} />
                )}
              </TabsContent>
            ))}
          </Tabs>
        </TabsContent>

        {/* ── INSIGHTS TAB ─────────────────────────────────────────────────── */}
        <TabsContent value="insights">
          {insightsLoading ? (
            <div className="space-y-4">
              {[...Array(3)].map((_, i) => <div key={i} className="h-32 bg-muted rounded-xl animate-pulse" />)}
            </div>
          ) : insights.length === 0 ? (
            <div className="text-center py-16 text-muted-foreground">
              <Sparkles className="w-12 h-12 mx-auto mb-4 opacity-40" />
              <p className="font-medium mb-1">No insights yet</p>
              <p className="text-sm">Upload documents and ask questions to let the AI learn your patterns.</p>
            </div>
          ) : (
            <div className="space-y-4">
              {insights.map((insight, index) => {
                const Icon = insight.icon;
                return (
                  <motion.div
                    key={insight.id}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.1 + index * 0.07 }}
                  >
                    <Card className="glass-card p-6 hover:shadow-card transition-all cursor-pointer border-l-4 border-l-primary">
                      <div className="flex gap-4">
                        <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${insightColors[insight.type] || 'from-gray-500 to-gray-600'} flex items-center justify-center flex-shrink-0`}>
                          <Icon className="w-6 h-6 text-white" />
                        </div>
                        <div className="flex-1">
                          <div className="flex items-start justify-between mb-2">
                            <div>
                              <h3 className="font-semibold text-foreground mb-0.5">{insight.title}</h3>
                              <span className="text-xs text-muted-foreground capitalize">{insight.type}</span>
                            </div>
                            <span className="text-xs text-muted-foreground">{insight.date}</span>
                          </div>
                          <p className="text-sm text-muted-foreground leading-relaxed">{insight.content}</p>
                        </div>
                      </div>
                    </Card>
                  </motion.div>
                );
              })}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}

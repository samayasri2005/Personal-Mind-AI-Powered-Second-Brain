import { useState, useEffect } from 'react';
import { api, UserProfile, ExternalSource } from '@/lib/api';
import { User, Target, FileText, CheckSquare, MessageSquare, TrendingUp, Zap, CheckCircle2 } from 'lucide-react';
import { motion } from 'framer-motion';
import { Progress } from '@/components/ui/progress';
import { Button } from '@/components/ui/button';
import { toast } from '@/hooks/use-toast';
import { RefreshCw } from 'lucide-react';

const SOURCE_ICONS: Record<string, string> = {
  todoist: '✅',
  gmail: '📧',
  slack: '💬',
  gcal: '📅',
  notion: '📝',
  github: '🐙',
  linear: '🔷',
};

const SOURCE_COLORS: Record<string, string> = {
  todoist: 'from-red-500 to-orange-500',
  gmail: 'from-blue-500 to-indigo-500',
  slack: 'from-purple-500 to-pink-500',
  gcal: 'from-green-500 to-teal-500',
  notion: 'from-gray-500 to-slate-600',
  github: 'from-gray-700 to-gray-900',
  linear: 'from-violet-500 to-purple-600',
};

export default function Profile() {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [integrations, setIntegrations] = useState<ExternalSource[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.getProfile(), api.getExternalSources()])
      .then(([prof, ext]) => {
        setProfile(prof);
        setIntegrations(ext);
      })
      .catch((e) => console.error('Failed to fetch profile:', e))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="p-8 max-w-4xl mx-auto">
        <div className="h-48 bg-muted rounded-xl animate-pulse" />
      </div>
    );
  }

  if (!profile) return null;

  const progressStats = [
    { label: 'Documents Processed', value: profile.progress.docsProcessed, max: 100, icon: FileText },
    { label: 'Tasks Completed', value: profile.progress.tasksCompleted, max: 50, icon: CheckSquare },
    { label: 'Chat Sessions', value: profile.progress.chatSessions, max: 200, icon: MessageSquare },
  ];

  return (
    <div className="p-8 max-w-4xl mx-auto">
      {/* Profile Card */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="glass-card rounded-2xl p-8 mb-8"
      >
        <div className="flex flex-col sm:flex-row items-center gap-6">
          <div className="w-24 h-24 rounded-2xl gradient-primary flex items-center justify-center">
            <User className="w-12 h-12 text-primary-foreground" />
          </div>
          <div className="text-center sm:text-left">
            <h1 className="text-2xl font-bold text-foreground">{profile.name}</h1>
            <div className="flex items-center gap-2 mt-2 justify-center sm:justify-start">
              <span className="px-3 py-1 rounded-full bg-primary/10 text-primary text-sm font-medium">
                {profile.template}
              </span>
            </div>
          </div>
        </div>
      </motion.div>

      {/* Connected Integrations */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.05 }}
        className="glass-card rounded-2xl p-6 mb-8"
      >
        <div className="flex items-center gap-3 mb-4">
          <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center">
            <Zap className="w-5 h-5 text-primary" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-foreground">Connected Integrations</h2>
            <p className="text-xs text-muted-foreground">{integrations.length} active sources</p>
          </div>
        </div>

        {integrations.length === 0 ? (
          <p className="text-sm text-muted-foreground py-4 text-center">
            No integrations connected yet.
          </p>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {integrations.map((src, index) => (
              <motion.div
                key={src.source}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.1 + index * 0.06 }}
                className="flex items-center gap-3 p-3 rounded-xl bg-background/60 border border-border/50"
              >
                <div className={`w-9 h-9 rounded-lg bg-gradient-to-br ${SOURCE_COLORS[src.source] || 'from-gray-500 to-gray-600'} flex items-center justify-center text-lg flex-shrink-0`}>
                  {SOURCE_ICONS[src.source] || '🔗'}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-foreground capitalize">{src.source}</p>
                  <p className="text-xs text-muted-foreground">{src.count} items synced</p>
                </div>
                <CheckCircle2 className="w-4 h-4 text-green-500 flex-shrink-0" />
              </motion.div>
            ))}
          </div>
        )}
      </motion.div>

      {/* Available Integrations */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="glass-card rounded-2xl p-6 mb-8"
      >
        <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-4">Available Integrations</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {['notion', 'github'].map((source) => {
            const isConnected = integrations.some(i => i.source === source);
            return (
              <div key={source} className="flex items-center justify-between p-4 rounded-xl border border-dashed border-border group hover:border-primary/50 transition-all">
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-lg bg-gradient-to-br ${SOURCE_COLORS[source]} flex items-center justify-center text-lg opacity-80 group-hover:opacity-100 transition-opacity`}>
                    {SOURCE_ICONS[source]}
                  </div>
                  <span className="font-medium text-foreground capitalize">{source}</span>
                </div>
                <Button
                  disabled={isConnected}
                  variant={isConnected ? "ghost" : "outline"}
                  size="sm"
                  onClick={async () => {
                    await api.connectSource(source);
                    const updated = await api.getExternalSources();
                    setIntegrations(updated);
                  }}
                >
                  {isConnected ? 'Connected' : 'Connect'}
                </Button>
              </div>
            );
          })}
        </div>
      </motion.div>

      {/* System Management */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.15 }}
        className="glass-card rounded-2xl p-6 mb-8 border-red-500/20"
      >
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-1">System Management</h2>
            <p className="text-xs text-muted-foreground">Populate your second brain with a curated "Golden Demo" state.</p>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={async () => {
              try {
                const res = await api.seedDemo();
                toast({ title: "Demo Seeded", description: res.message });
                // Refresh data
                const [prof, ext] = await Promise.all([api.getProfile(), api.getExternalSources()]);
                setProfile(prof);
                setIntegrations(ext);
              } catch (e) {
                toast({ title: "Seeding Failed", variant: "destructive" });
              }
            }}
            className="gap-2"
          >
            <RefreshCw className="w-4 h-4" />
            Seed Golden Demo
          </Button>
        </div>
      </motion.div>

      {/* Focus Areas */}
      {profile.focusAreas.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="glass-card rounded-2xl p-6 mb-8"
        >
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-xl bg-accent/10 flex items-center justify-center">
              <Target className="w-5 h-5 text-accent" />
            </div>
            <h2 className="text-lg font-semibold text-foreground">Focus Areas</h2>
          </div>
          <div className="flex flex-wrap gap-2">
            {profile.focusAreas.map((area, index) => (
              <motion.span
                key={area}
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 0.2 + index * 0.05 }}
                className="px-4 py-2 rounded-lg bg-secondary text-secondary-foreground text-sm font-medium"
              >
                {area}
              </motion.span>
            ))}
          </div>
        </motion.div>
      )}

      {/* Progress Summary */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="glass-card rounded-2xl p-6"
      >
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-xl bg-success/10 flex items-center justify-center">
            <TrendingUp className="w-5 h-5 text-success" />
          </div>
          <h2 className="text-lg font-semibold text-foreground">Progress Summary</h2>
        </div>

        <div className="space-y-6">
          {progressStats.map((stat, index) => {
            const Icon = stat.icon;
            const percentage = Math.min(Math.round((stat.value / stat.max) * 100), 100);
            return (
              <motion.div
                key={stat.label}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.3 + index * 0.08 }}
              >
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <Icon className="w-4 h-4 text-muted-foreground" />
                    <span className="text-sm font-medium text-foreground">{stat.label}</span>
                  </div>
                  <span className="text-sm text-muted-foreground">{stat.value} / {stat.max}</span>
                </div>
                <Progress value={percentage} className="h-2" />
              </motion.div>
            );
          })}
        </div>
      </motion.div>
    </div>
  );
}

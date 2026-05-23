import { useState, useEffect, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Network, Zap, Filter, Search, FileText, CheckSquare, Activity, Github, Mail, Calendar, Layout } from 'lucide-react';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { api } from '@/lib/api';

interface Node {
  id: string;
  label: string;
  type: 'topic' | 'document' | 'External';
  source?: string;
  x: number;
  y: number;
  vx?: number;
  vy?: number;
  metadata?: any;
}

interface Edge {
  source: string;
  target: string;
}

export default function KnowledgeGraph() {
  const [data, setData] = useState<{ nodes: Node[]; links: Edge[] }>({ nodes: [], links: [] });
  const [totalConnections, setTotalConnections] = useState(0);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedType, setSelectedType] = useState<'all' | 'topic' | 'document' | 'External'>('all');
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getGraph(), api.getDashboard()])
      .then(([graphData, dashboardData]) => {
        // Initial positions in a circle/spread to avoid immediate massive overlaps
        const positionedNodes = graphData.nodes.map((node: any, idx: number) => {
          const angle = (idx / graphData.nodes.length) * 2 * Math.PI;
          const radius = 20 + Math.random() * 20;
          return {
            ...node,
            x: 50 + Math.cos(angle) * radius,
            y: 50 + Math.sin(angle) * radius,
            vx: 0,
            vy: 0,
          };
        });
        setData({ nodes: positionedNodes, links: graphData.links });
        setTotalConnections(dashboardData.stats.totalConnections);
      })
      .catch((e) => console.error('Failed to fetch graph:', e));
  }, []);

  // Simple local force simulation
  useEffect(() => {
    if (data.nodes.length === 0) return;

    const timer = setInterval(() => {
      setData(prev => {
        const nodes = prev.nodes.map(n => ({ ...n }));
        const links = prev.links;
        const attractionK = 0.02;
        const repulsionK = 100;
        const centerForce = 0.005;

        // Apply forces
        for (let i = 0; i < nodes.length; i++) {
          const node = nodes[i];

          // Force to center
          node.vx! += (50 - node.x) * centerForce;
          node.vy! += (50 - node.y) * centerForce;

          // Repulsion from other nodes
          for (let j = 0; j < nodes.length; j++) {
            if (i === j) continue;
            const other = nodes[j];
            const dx = node.x - other.x;
            const dy = node.y - other.y;
            const distSq = dx * dx + dy * dy;
            const dist = Math.sqrt(distSq) || 1;

            if (dist < 20) {
              const force = repulsionK / (distSq + 1);
              node.vx! += (dx / dist) * force * 0.1;
              node.vy! += (dy / dist) * force * 0.1;
            }
          }

          // Attraction for linked nodes
          links.forEach(link => {
            if (link.source === node.id || link.target === node.id) {
              const otherId = link.source === node.id ? link.target : link.source;
              const other = nodes.find(n => n.id === otherId);
              if (other) {
                const dx = other.x - node.x;
                const dy = other.y - node.y;
                node.vx! += dx * attractionK;
                node.vy! += dy * attractionK;
              }
            }
          });

          // Dampening
          node.vx! *= 0.9;
          node.vy! *= 0.9;

          // Update position
          node.x += node.vx!;
          node.y += node.vy!;

          // Keep in bounds
          node.x = Math.max(10, Math.min(90, node.x));
          node.y = Math.max(10, Math.min(90, node.y));
        }

        return { ...prev, nodes };
      });
    }, 100);

    return () => clearInterval(timer);
  }, [data.nodes.length === 0]);

  const handleNodeAction = (node: Node) => {
    if (node.metadata?.url) {
      window.open(node.metadata.url, '_blank');
    } else {
      // Fallback or specific document view logic
      alert(`Opening ${node.label} (${node.type})`);
    }
  };

  const filteredNodes = useMemo(() => {
    return data.nodes.filter(node => {
      const matchesSearch = node.label.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesType = selectedType === 'all' || node.type === selectedType;
      return matchesSearch && matchesType;
    });
  }, [data.nodes, searchQuery, selectedType]);

  const activeLinks = useMemo(() => {
    const nodeIds = new Set(filteredNodes.map(n => n.id));
    return data.links.filter(link => nodeIds.has(link.source) && nodeIds.has(link.target));
  }, [filteredNodes, data.links]);

  const getNodeColor = (node: Node) => {
    if (node.source === 'github') return '#24292f'; // github dark
    if (node.source === 'notion') return '#000000'; // notion black
    if (node.source === 'gmail' || node.source === 'google') return '#ea4335'; // google red
    if (node.source === 'todoist') return '#e44332'; // todoist red

    switch (node.type) {
      case 'topic': return '#3b82f6'; // blue
      case 'document': return '#a855f7'; // purple
      case 'External': return '#f97316'; // orange
      default: return '#64748b';
    }
  };

  const getNodeIcon = (node: Node) => {
    if (node.source === 'github') return Github;
    if (node.source === 'notion') return Layout;
    if (node.source === 'gmail' || node.source === 'google') return Mail;
    if (node.source === 'gcal') return Calendar;

    switch (node.type) {
      case 'topic': return Zap;
      case 'document': return FileText;
      case 'External': return CheckSquare;
      default: return Activity;
    }
  };

  return (
    <div className="p-8 max-w-7xl mx-auto h-[calc(100vh-64px)] flex flex-col">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-between mb-8 flex-shrink-0"
      >
        <div>
          <div className="flex items-center gap-3 mb-1">
            <div className="w-8 h-8 rounded-lg gradient-primary flex items-center justify-center">
              <Network className="w-4 h-4 text-primary-foreground" />
            </div>
            <h1 className="text-2xl font-bold text-foreground">Knowledge Graph</h1>
          </div>
          <p className="text-sm text-muted-foreground">Visualize real-time connections in your second brain</p>
        </div>

        <div className="flex items-center gap-4">
          <div className="relative w-64">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
            <Input
              placeholder="Search nodes..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-9 h-9"
            />
          </div>
          <div className="flex bg-secondary/50 p-1 rounded-lg">
            {(['all', 'topic', 'document', 'External'] as const).map((type) => (
              <button
                key={type}
                onClick={() => setSelectedType(type)}
                className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${selectedType === type
                  ? 'bg-card text-foreground shadow-sm'
                  : 'text-muted-foreground hover:text-foreground'
                  }`}
              >
                {type.charAt(0).toUpperCase() + type.slice(1)}
              </button>
            ))}
          </div>
        </div>
      </motion.div>

      {/* Graph Area */}
      <div className="flex-1 min-h-0 relative glass-card rounded-2xl overflow-hidden border-border/50 bg-background/40 backdrop-blur-xl group">
        {/* SVG Background Pattern */}
        <div className="absolute inset-0 opacity-[0.03] pointer-events-none">
          <svg width="100%" height="100%">
            <pattern id="graph-grid" width="40" height="40" patternUnits="userSpaceOnUse">
              <circle cx="20" cy="20" r="1.5" fill="currentColor" />
            </pattern>
            <rect width="100%" height="100%" fill="url(#graph-grid)" />
          </svg>
        </div>

        {/* Real Graph SVG */}
        <svg className="absolute inset-0 w-full h-full">
          {/* Edges */}
          {activeLinks.map((link, i) => {
            const sourceNode = data.nodes.find(n => n.id === link.source);
            const targetNode = data.nodes.find(n => n.id === link.target);
            if (!sourceNode || !targetNode) return null;

            const isHighlighted = hoveredNode === link.source || hoveredNode === link.target;

            return (
              <line
                key={`${link.source}-${link.target}`}
                x1={`${sourceNode.x}%`}
                y1={`${sourceNode.y}%`}
                x2={`${targetNode.x}%`}
                y2={`${targetNode.y}%`}
                stroke={isHighlighted ? "var(--primary)" : "currentColor"}
                strokeWidth={isHighlighted ? 2 : 1}
                className="transition-all duration-300"
                style={{ opacity: isHighlighted ? 0.6 : 0.15 }}
              />
            );
          })}

          {/* Nodes as foreignObjects for rich UI */}
          {filteredNodes.map((node, i) => {
            const Icon = getNodeIcon(node);
            const nodeColor = getNodeColor(node);
            const isHovered = hoveredNode === node.id;
            const isRelated = activeLinks.some(l =>
              (l.source === node.id && l.target === hoveredNode) ||
              (l.target === node.id && l.source === hoveredNode)
            );

            return (
              <foreignObject
                key={node.id}
                x={`${node.x}%`}
                y={`${node.y}%`}
                width="160"
                height="60"
                style={{ overflow: 'visible', transition: 'x 0.1s, y 0.1s', transform: 'translate(-80px, -30px)' }}
                onMouseEnter={() => setHoveredNode(node.id)}
                onMouseLeave={() => setHoveredNode(null)}
                onClick={() => handleNodeAction(node)}
              >
                <div
                  style={{
                    scale: isHovered ? 1.05 : 1,
                    opacity: hoveredNode ? (isHovered || isRelated ? 1 : 0.3) : 1,
                  }}
                  className={`flex items-center gap-3 p-2.5 rounded-xl border transition-all cursor-pointer ${isHovered
                    ? 'bg-card shadow-lg border-primary/50'
                    : 'bg-background/80 border-border/50'
                    }`}
                >
                  <div className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0`} style={{ backgroundColor: `${nodeColor}20`, color: nodeColor }}>
                    <Icon className="w-4 h-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-[11px] font-semibold text-foreground truncate w-24">{node.label}</p>
                    <p className="text-[9px] text-muted-foreground uppercase tracking-wider">{node.source || node.type}</p>
                  </div>
                </div>
              </foreignObject>
            );
          })}
        </svg>

        {filteredNodes.length === 0 && (
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <div className="text-center">
              <Network className="w-12 h-12 text-muted-foreground mx-auto mb-3 opacity-20" />
              <p className="text-sm text-muted-foreground/60">No matching connections found</p>
            </div>
          </div>
        )}
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-3 gap-6 mt-8 flex-shrink-0">
        {[
          { label: 'Total Nodes', value: data.nodes.length, icon: Activity },
          { label: 'Total Connections', value: totalConnections, icon: Network },
          { label: 'Most Connected', value: filteredNodes[0]?.label || 'Initial Brain', icon: Zap },
        ].map((stat, i) => {
          const Icon = stat.icon;
          return (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 + i * 0.1 }}
              className="glass-card rounded-xl p-5 border-border/50"
            >
              <div className="flex items-center gap-3 mb-3">
                <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center">
                  <Icon className="w-4 h-4 text-primary" />
                </div>
                <span className="text-xs font-medium text-muted-foreground">{stat.label}</span>
              </div>
              <p className="text-2xl font-bold text-foreground truncate">{stat.value}</p>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}

import { useState, useEffect, useRef } from 'react';
import { api, Document, ExternalSource, ExternalSourceItem } from '@/lib/api';
import { DocumentCard } from '@/components/knowledge/DocumentCard';
import { DocumentPreviewModal } from '@/components/knowledge/DocumentPreviewModal';
import { Upload, FolderOpen, Search, Plus, Zap, ArrowLeft, Calendar, Tag } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { motion } from 'framer-motion';
import { toast } from '@/hooks/use-toast';

const categories = [
  { key: 'projects', label: 'Projects', description: 'Active initiatives' },
  { key: 'areas', label: 'Areas', description: 'Ongoing responsibilities' },
  { key: 'resources', label: 'Resources', description: 'Reference materials' },
  { key: 'archives', label: 'Archives', description: 'Completed items' },
] as const;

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

export default function Knowledge() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [externalSources, setExternalSources] = useState<ExternalSource[]>([]);
  const [selectedSource, setSelectedSource] = useState<ExternalSource | null>(null);
  const [loading, setLoading] = useState(true);
  const [extLoading, setExtLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [selectedDoc, setSelectedDoc] = useState<Document | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [activeCategory, setActiveCategory] = useState<Document['category']>('projects');
  const [activeTab, setActiveTab] = useState('projects');
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const fetchDocs = async () => {
      try {
        const docs = await api.getDocuments();
        setDocuments(docs);
      } catch (error) {
        console.error('Failed to fetch documents:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchDocs();
  }, []);

  useEffect(() => {
    const fetchExternal = async () => {
      try {
        const sources = await api.getExternalSources();
        setExternalSources(sources);
      } catch (error) {
        console.error('Failed to fetch external sources:', error);
      } finally {
        setExtLoading(false);
      }
    };
    fetchExternal();
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    try {
      const newDoc = await api.uploadDocument(file, activeCategory);
      setDocuments(prev => [newDoc, ...prev]);
      toast({
        title: 'Document uploaded',
        description: `${file.name} has been added to ${activeCategory}`,
      });
    } catch (error) {
      toast({
        title: 'Upload failed',
        description: 'Please try again',
        variant: 'destructive',
      });
    } finally {
      setUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const filteredDocs = documents.filter(doc =>
    doc.category === activeCategory &&
    doc.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const isExternalTab = activeTab === 'external';

  return (
    <div className="p-8 max-w-7xl mx-auto">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8"
      >
        <div>
          {selectedSource ? (
            <div className="flex items-center gap-3">
              <button
                onClick={() => setSelectedSource(null)}
                className="flex items-center gap-1 text-muted-foreground hover:text-foreground transition-colors"
              >
                <ArrowLeft className="w-4 h-4" />
                <span className="text-sm">Back to External Sources</span>
              </button>
            </div>
          ) : (
            <>
              <h1 className="text-3xl font-bold text-foreground">Knowledge Base</h1>
              <p className="text-muted-foreground mt-1">
                {isExternalTab
                  ? 'Data synced from your connected external apps'
                  : 'Organize your documents using PARA methodology'}
              </p>
            </>
          )}
        </div>
        {!isExternalTab && (
          <div className="flex gap-3">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input
                placeholder="Search documents..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10 w-64"
              />
            </div>
            <input
              ref={fileInputRef}
              type="file"
              onChange={handleUpload}
              className="hidden"
              accept=".pdf,.md,.txt,.doc,.docx"
            />
            <Button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="gradient-primary border-0"
            >
              {uploading ? (
                <span className="flex items-center gap-2">
                  <span className="w-4 h-4 border-2 border-primary-foreground/30 border-t-primary-foreground rounded-full animate-spin" />
                  Uploading...
                </span>
              ) : (
                <>
                  <Plus className="w-4 h-4 mr-2" />
                  Upload
                </>
              )}
            </Button>
          </div>
        )}
      </motion.div>

      {/* Tabs */}
      <Tabs value={activeTab} onValueChange={(v) => {
        setActiveTab(v);
        setSelectedSource(null);
        if (v !== 'external') setActiveCategory(v as Document['category']);
      }}>
        <TabsList className="mb-6 bg-secondary/50 p-1">
          {categories.map((cat) => (
            <TabsTrigger
              key={cat.key}
              value={cat.key}
              className="data-[state=active]:bg-card data-[state=active]:shadow-sm"
            >
              {cat.label}
            </TabsTrigger>
          ))}
          <TabsTrigger
            value="external"
            className="data-[state=active]:bg-card data-[state=active]:shadow-sm flex items-center gap-1.5"
          >
            <Zap className="w-3.5 h-3.5" />
            External
          </TabsTrigger>
        </TabsList>

        {/* PARA Category Tabs */}
        {categories.map((cat) => (
          <TabsContent key={cat.key} value={cat.key}>
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mb-4">
              <p className="text-sm text-muted-foreground">{cat.description}</p>
            </motion.div>

            {loading ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {[...Array(6)].map((_, i) => (
                  <div key={i} className="h-24 bg-muted rounded-xl animate-pulse" />
                ))}
              </div>
            ) : filteredDocs.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {filteredDocs.map((doc, index) => (
                  <DocumentCard
                    key={doc.id}
                    document={doc}
                    onClick={() => setSelectedDoc(doc)}
                    delay={index * 0.05}
                  />
                ))}
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center py-16 text-center">
                <div className="w-16 h-16 rounded-2xl bg-muted flex items-center justify-center mb-4">
                  <FolderOpen className="w-8 h-8 text-muted-foreground" />
                </div>
                <h3 className="text-lg font-medium text-foreground mb-1">No documents yet</h3>
                <p className="text-sm text-muted-foreground mb-4">
                  Upload your first document to get started
                </p>
                <Button variant="outline" onClick={() => fileInputRef.current?.click()}>
                  <Upload className="w-4 h-4 mr-2" />
                  Upload Document
                </Button>
              </div>
            )}
          </TabsContent>
        ))}

        {/* External Sources Tab */}
        <TabsContent value="external">
          {extLoading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {[...Array(3)].map((_, i) => (
                <div key={i} className="h-32 bg-muted rounded-xl animate-pulse" />
              ))}
            </div>
          ) : selectedSource ? (
            /* Source Detail View */
            <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }}>
              <div className="flex items-center gap-3 mb-6">
                <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${SOURCE_COLORS[selectedSource.source] || 'from-gray-500 to-gray-600'} flex items-center justify-center text-lg`}>
                  {SOURCE_ICONS[selectedSource.source] || '🔗'}
                </div>
                <div>
                  <h2 className="text-xl font-bold text-foreground capitalize">{selectedSource.source}</h2>
                  <p className="text-sm text-muted-foreground">{selectedSource.count} synced items</p>
                </div>
              </div>
              <div className="space-y-3">
                {selectedSource.items.length === 0 ? (
                  <p className="text-muted-foreground text-center py-8">No items from this source yet.</p>
                ) : (
                  selectedSource.items.map((item, index) => (
                    <motion.div
                      key={item.id}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: index * 0.04 }}
                      className="glass-card rounded-xl p-4 border border-border/50 hover:border-primary/30 transition-all"
                    >
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <p className="font-medium text-foreground text-sm">{item.title}</p>
                          <div className="flex items-center gap-3 mt-1.5 flex-wrap">
                            <span className="flex items-center gap-1 text-xs text-muted-foreground">
                              <Tag className="w-3 h-3" />
                              {item.type}
                            </span>
                            {item.due_datetime && (
                              <span className="flex items-center gap-1 text-xs text-muted-foreground">
                                <Calendar className="w-3 h-3" />
                                Due {new Date(item.due_datetime).toLocaleDateString()}
                              </span>
                            )}
                            {item.created_at && (
                              <span className="text-xs text-muted-foreground/70">
                                Synced {new Date(item.created_at).toLocaleDateString()}
                              </span>
                            )}
                          </div>
                        </div>
                        <span className={`text-xs px-2 py-0.5 rounded-full bg-gradient-to-r ${SOURCE_COLORS[selectedSource.source] || 'from-gray-500 to-gray-600'} text-white font-medium capitalize ml-3 flex-shrink-0`}>
                          {item.type}
                        </span>
                      </div>
                    </motion.div>
                  ))
                )}
              </div>
            </motion.div>
          ) : (
            /* Sources Grid View */
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
              {externalSources.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-16 text-center">
                  <div className="w-16 h-16 rounded-2xl bg-muted flex items-center justify-center mb-4">
                    <Zap className="w-8 h-8 text-muted-foreground" />
                  </div>
                  <h3 className="text-lg font-medium text-foreground mb-1">No external sources yet</h3>
                  <p className="text-sm text-muted-foreground max-w-sm">
                    Connect apps like Todoist, Gmail, or Slack through the integrations to see synced data here.
                  </p>
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
                  {externalSources.map((src, index) => (
                    <motion.div
                      key={src.source}
                      initial={{ opacity: 0, scale: 0.95 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ delay: index * 0.07 }}
                      onClick={() => setSelectedSource(src)}
                      className="glass-card rounded-2xl p-6 cursor-pointer hover:shadow-card transition-all hover:-translate-y-1 border-2 border-transparent hover:border-primary/30"
                    >
                      <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${SOURCE_COLORS[src.source] || 'from-gray-500 to-gray-600'} flex items-center justify-center text-2xl mb-4`}>
                        {SOURCE_ICONS[src.source] || '🔗'}
                      </div>
                      <h3 className="font-semibold text-foreground capitalize mb-1">{src.source}</h3>
                      <p className="text-sm text-muted-foreground">
                        {src.count} {src.count === 1 ? 'item' : 'items'} synced
                      </p>
                      <div className="mt-3 flex items-center gap-1">
                        <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
                        <span className="text-xs text-green-500 font-medium">Connected</span>
                      </div>
                    </motion.div>
                  ))}
                </div>
              )}
            </motion.div>
          )}
        </TabsContent>
      </Tabs>

      {/* Preview Modal */}
      <DocumentPreviewModal
        document={selectedDoc}
        open={!!selectedDoc}
        onClose={() => setSelectedDoc(null)}
      />
    </div>
  );
}

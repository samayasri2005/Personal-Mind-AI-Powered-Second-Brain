import { cn } from '@/lib/utils';
import { ChatMessage } from '@/lib/api';
import { User, Brain } from 'lucide-react';
import { motion } from 'framer-motion';
import ReactMarkdown from 'react-markdown';

interface ChatBubbleProps {
  message: ChatMessage;
}

export function ChatBubble({ message }: ChatBubbleProps) {
  const isUser = message.role === 'user';

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className={cn('flex gap-3', isUser && 'flex-row-reverse')}
    >
      <div className={cn(
        'w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0',
        isUser ? 'bg-secondary' : 'gradient-primary'
      )}>
        {isUser ? (
          <User className="w-4 h-4 text-secondary-foreground" />
        ) : (
          <Brain className="w-4 h-4 text-primary-foreground" />
        )}
      </div>
      <div className={cn(
        'max-w-[75%] rounded-2xl px-4 py-3',
        isUser ? 'bg-primary text-primary-foreground' : 'glass-card'
      )}>
        <div className="text-sm prose prose-sm dark:prose-invert max-w-none leading-relaxed">
          <ReactMarkdown>{message.content}</ReactMarkdown>
        </div>

        {/* Citations / Sources */}
        {!isUser && message.sources && message.sources.length > 0 && (
          <div className="mt-4 pt-3 border-t border-border/50 flex flex-wrap gap-2">
            {message.sources.map((source, i) => (
              <div
                key={source.id}
                title={source.name}
                className="flex items-center gap-1.5 px-2 py-1 rounded-md bg-secondary/50 text-[10px] font-medium text-muted-foreground hover:bg-secondary transition-colors cursor-help border border-border/50"
              >
                <div className="w-1.5 h-1.5 rounded-full bg-primary/40" />
                <span className="max-w-[120px] truncate">{source.name}</span>
                <span className="opacity-50">[{i + 1}]</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </motion.div>
  );
}

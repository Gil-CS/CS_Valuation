import React from 'react';
import { Source } from '../types';
import { ExternalLink, Search } from 'lucide-react';

interface SourceBadgeProps {
  sources: Source[];
}

export const SourceBadge: React.FC<SourceBadgeProps> = ({ sources }) => {
  if (!sources || sources.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-2 mt-3">
      {sources.map((source, index) => {
        const [name, url] = source;
        
        const safeUrl = url ? url.trim() : '';
        const isValidUrl = safeUrl.startsWith('http');
        
        // Check if it's a Google Search Verification link
        const isSearchLink = safeUrl.includes('google.com/search');
        
        if (!isValidUrl) return null;

        // CASE 1: Search Verification Link (Blue Badge)
        if (isSearchLink) {
            return (
                <a
                  key={index}
                  href={safeUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium text-blue-700 bg-blue-50 border border-blue-200 rounded-md hover:bg-blue-100 transition-colors"
                  title="Verified via Search. Click to see results."
                >
                  <Search size={12} />
                  <span className="truncate max-w-[200px]">{name}</span>
                </a>
            );
        }

        // CASE 2: Direct Link (Green Badge - Trusted Source)
        return (
          <div 
            key={index} 
            className="inline-flex items-center bg-emerald-50 border border-emerald-200 rounded-md overflow-hidden group"
          >
            <a
              href={safeUrl}
              target="_blank"
              rel="noopener noreferrer"
              referrerPolicy="no-referrer"
              className="flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium text-emerald-700 hover:bg-emerald-100 transition-colors max-w-[200px]"
              title={`Source: ${name}`}
            >
              <span className="truncate">{name}</span>
              <ExternalLink size={12} className="text-emerald-500 shrink-0" />
            </a>
          </div>
        );
      })}
    </div>
  );
};
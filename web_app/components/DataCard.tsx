import React from 'react';
import { ExtractedData } from '../types';
import { SourceBadge } from './SourceBadge';

interface DataCardProps {
  label: string;
  data: ExtractedData;
  className?: string;
}

export const DataCard: React.FC<DataCardProps> = ({ label, data, className = "" }) => {
  const [content, sources] = data;

  return (
    <div className={`p-4 bg-white rounded-lg border border-slate-200 shadow-sm ${className}`}>
      <h4 className="text-sm font-semibold text-slate-500 uppercase tracking-wider mb-2">
        {label}
      </h4>
      <p className="text-slate-800 text-base leading-relaxed whitespace-pre-wrap">
        {content}
      </p>
      <SourceBadge sources={sources} />
    </div>
  );
};

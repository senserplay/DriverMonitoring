/**
 * List of monitoring sessions with click-to-select
 */
import { useTranslation } from 'react-i18next';
import { getDateLocale } from '@/i18n';
import type { MonitoringSession } from '@/types';

interface SessionsListProps {
  sessions: MonitoringSession[];
  selectedId: string | null;
  onSelect: (session: MonitoringSession) => void;
}

function formatDuration(seconds: number | null, isRu: boolean): string {
  if (!seconds) return '—';
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  if (isRu) {
    return m > 0 ? `${m}м ${s}с` : `${s}с`;
  }
  return m > 0 ? `${m}m ${s}s` : `${s}s`;
}

function formatDate(iso: string, locale: string): string {
  return new Date(iso).toLocaleString(locale, {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function fatigueBadge(score: number | null) {
  if (score === null) return null;
  const pct = Math.round(score * 100);
  const color =
    score > 0.75
      ? 'bg-red-100 text-red-700'
      : score > 0.5
      ? 'bg-yellow-100 text-yellow-700'
      : 'bg-green-100 text-green-700';
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${color}`}>
      {pct}%
    </span>
  );
}

export const SessionsList = ({ sessions, selectedId, onSelect }: SessionsListProps) => {
  const { t, i18n } = useTranslation();
  const dateLocale = getDateLocale();
  const isRu = i18n.language.startsWith('ru');

  if (sessions.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500 text-sm">{t('sessions.empty')}</div>
    );
  }

  const sessionTitle = (session: MonitoringSession) =>
    session.title || t('sessions.defaultTitle', { id: session.id.slice(0, 8) });

  return (
    <>
      {/* Mobile: cards */}
      <div className="md:hidden space-y-3">
        {sessions.map((session) => {
          const isSelected = session.id === selectedId;
          return (
            <button
              key={session.id}
              type="button"
              onClick={() => onSelect(session)}
              className={`w-full text-left p-4 rounded-lg border transition-colors ${
                isSelected
                  ? 'bg-blue-50 border-blue-200'
                  : 'bg-white border-gray-200 hover:bg-gray-50'
              }`}
            >
              <div className="flex justify-between items-start gap-2 mb-2">
                <p className="font-medium text-gray-900 truncate">{sessionTitle(session)}</p>
                {fatigueBadge(session.avg_fatigue_score)}
              </div>
              <p className="text-xs text-gray-500 mb-2">
                {formatDate(session.started_at, dateLocale)}
              </p>
              <div className="grid grid-cols-3 gap-2 text-xs text-gray-600">
                <div>
                  <span className="text-gray-400 block">{t('sessions.duration')}</span>
                  {formatDuration(session.duration_seconds, isRu)}
                </div>
                <div>
                  <span className="text-gray-400 block">{t('sessions.alerts')}</span>
                  <span
                    className={
                      session.total_alerts > 0 ? 'text-red-600 font-medium' : 'text-gray-400'
                    }
                  >
                    {session.total_alerts}
                  </span>
                </div>
                <div>
                  <span className="text-gray-400 block">{t('sessions.frames')}</span>
                  {session.total_frames}
                </div>
              </div>
              <p className="mt-2 text-xs">
                {session.is_active ? (
                  <span className="inline-flex items-center gap-1 text-green-600">
                    <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
                    {t('sessions.active')}
                  </span>
                ) : (
                  <span className="text-gray-400">{t('sessions.completed')}</span>
                )}
              </p>
            </button>
          );
        })}
      </div>

      {/* Desktop: table */}
      <div className="hidden md:block overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-500 text-xs uppercase tracking-wide">
              <th className="pb-3 pr-4">{t('sessions.startDate')}</th>
              <th className="pb-3 pr-4">{t('sessions.title')}</th>
              <th className="pb-3 pr-4">{t('sessions.duration')}</th>
              <th className="pb-3 pr-4">{t('sessions.frames')}</th>
              <th className="pb-3 pr-4">{t('sessions.alerts')}</th>
              <th className="pb-3 pr-4">{t('sessions.avgFatigue')}</th>
              <th className="pb-3">{t('sessions.status')}</th>
            </tr>
          </thead>
          <tbody>
            {sessions.map((session) => {
              const isSelected = session.id === selectedId;
              return (
                <tr
                  key={session.id}
                  onClick={() => onSelect(session)}
                  className={`border-b border-gray-100 cursor-pointer transition-colors ${
                    isSelected ? 'bg-blue-50' : 'hover:bg-gray-50'
                  }`}
                >
                  <td className="py-3 pr-4 text-gray-700 whitespace-nowrap">
                    {formatDate(session.started_at, dateLocale)}
                  </td>
                  <td className="py-3 pr-4 text-gray-900 max-w-[180px] truncate">
                    {sessionTitle(session)}
                  </td>
                  <td className="py-3 pr-4 text-gray-600">
                    {formatDuration(session.duration_seconds, isRu)}
                  </td>
                  <td className="py-3 pr-4 text-gray-600">{session.total_frames}</td>
                  <td className="py-3 pr-4">
                    {session.total_alerts > 0 ? (
                      <span className="text-red-600 font-medium">{session.total_alerts}</span>
                    ) : (
                      <span className="text-gray-400">0</span>
                    )}
                  </td>
                  <td className="py-3 pr-4">{fatigueBadge(session.avg_fatigue_score)}</td>
                  <td className="py-3">
                    {session.is_active ? (
                      <span className="inline-flex items-center gap-1 text-green-600 text-xs">
                        <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
                        {t('sessions.active')}
                      </span>
                    ) : (
                      <span className="text-gray-400 text-xs">{t('sessions.completed')}</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </>
  );
};

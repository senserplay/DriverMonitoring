/**
 * Session detail panel: key stats + fatigue-over-time chart
 */
import { useState, useEffect, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler,
  type TooltipItem,
} from 'chart.js';
import { getDateLocale } from '@/i18n';
import { analyticsService } from '@/services/analytics';
import type { MonitoringSession, SessionAnalytics } from '@/types';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

interface SessionDetailProps {
  session: MonitoringSession;
  onClose: () => void;
}

interface StatCardProps {
  label: string;
  value: string;
  sub?: string;
  color?: string;
}

const StatCard = ({ label, value, sub, color = 'text-gray-900' }: StatCardProps) => (
  <div className="bg-gray-50 rounded-lg p-4">
    <p className="text-xs text-gray-500 mb-1">{label}</p>
    <p className={`text-2xl font-bold ${color}`}>{value}</p>
    {sub && <p className="text-xs text-gray-400 mt-1">{sub}</p>}
  </div>
);

function formatDuration(seconds: number | null, isRu: boolean): string {
  if (!seconds) return '—';
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  if (isRu) {
    if (h > 0) return `${h}ч ${m}м ${s}с`;
    return m > 0 ? `${m}м ${s}с` : `${s}с`;
  }
  if (h > 0) return `${h}h ${m}m ${s}s`;
  return m > 0 ? `${m}m ${s}s` : `${s}s`;
}

function formatTime(iso: string, locale: string): string {
  return new Date(iso).toLocaleTimeString(locale, {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}

function fatigueColor(score: number): string {
  if (score > 0.75) return 'text-red-600';
  if (score > 0.5) return 'text-yellow-600';
  return 'text-green-600';
}

export const SessionDetail = ({ session, onClose }: SessionDetailProps) => {
  const { t, i18n } = useTranslation();
  const dateLocale = getDateLocale();
  const isRu = i18n.language.startsWith('ru');

  const [analytics, setAnalytics] = useState<SessionAnalytics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    setAnalytics(null);
    analyticsService
      .getSessionAnalytics(session.id)
      .then(setAnalytics)
      .catch(() => setAnalytics(null))
      .finally(() => setLoading(false));
  }, [session.id]);

  const avgFatigue = session.avg_fatigue_score ?? analytics?.avg_fatigue_score ?? 0;
  const maxFatigue = session.max_fatigue_score ?? analytics?.max_fatigue_score ?? 0;

  const fatiguePoints = analytics?.fatigue_over_time ?? [];
  const attentionPoints = analytics?.attention_over_time ?? [];
  const avgAttention =
    attentionPoints.length > 0
      ? (attentionPoints.reduce((s, p) => s + p.attention_score, 0) /
          attentionPoints.length) *
        100
      : null;

  const chartLabels = fatiguePoints.map((p) => formatTime(p.timestamp, dateLocale));

  const chartData = useMemo(
    () => ({
      labels: chartLabels,
      datasets: [
        {
          label: t('sessionDetail.fatigue'),
          data: fatiguePoints.map((p) => p.fatigue_score * 100),
          borderColor: 'rgb(234, 179, 8)',
          backgroundColor: 'rgba(234, 179, 8, 0.08)',
          fill: true,
          tension: 0.3,
          pointRadius: fatiguePoints.length > 100 ? 0 : 2,
          yAxisID: 'y',
        },
        {
          label: t('sessionDetail.attention'),
          data: attentionPoints.map((p) => p.attention_score * 100),
          borderColor: 'rgb(59, 130, 246)',
          backgroundColor: 'rgba(59, 130, 246, 0.08)',
          fill: true,
          tension: 0.3,
          pointRadius: attentionPoints.length > 100 ? 0 : 2,
          yAxisID: 'y',
        },
      ],
    }),
    [chartLabels, fatiguePoints, attentionPoints, t, i18n.language]
  );

  const chartOptions = useMemo(
    () => ({
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        legend: { display: true, position: 'top' as const },
        title: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx: TooltipItem<'line'>) => {
              const y = ctx.parsed.y;
              if (y == null) return '';
              return `${ctx.dataset.label}: ${Number(y).toFixed(1)}%`;
            },
          },
        },
      },
      scales: {
        x: {
          ticks: { maxTicksLimit: 8, font: { size: 11 } },
        },
        y: {
          beginAtZero: true,
          max: 100,
          ticks: {
            callback: (v: number | string) => v + '%',
            font: { size: 11 },
          },
        },
      },
    }),
    [i18n.language]
  );

  const title =
    session.title || t('sessionDetail.defaultTitle', { id: session.id.slice(0, 8) });

  return (
    <div className="bg-white rounded-lg shadow border border-blue-100 p-4 sm:p-6">
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3 mb-5">
        <div className="min-w-0 flex-1">
          <h3 className="text-lg font-semibold text-gray-900 truncate">{title}</h3>
          <p className="text-sm text-gray-500 mt-0.5">
            {new Date(session.started_at).toLocaleString(dateLocale)}
            {session.ended_at && (
              <> — {new Date(session.ended_at).toLocaleString(dateLocale)}</>
            )}
          </p>
        </div>
        <button
          onClick={onClose}
          type="button"
          className="self-end sm:self-start text-gray-400 hover:text-gray-600 shrink-0 p-1"
          aria-label={t('sessionDetail.close')}
        >
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M6 18L18 6M6 6l12 12"
            />
          </svg>
        </button>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
        <StatCard
          label={t('sessionDetail.duration')}
          value={formatDuration(session.duration_seconds, isRu)}
        />
        <StatCard
          label={t('sessionDetail.framesProcessed')}
          value={String(session.total_frames)}
        />
        <StatCard
          label={t('sessionDetail.alerts')}
          value={String(session.total_alerts)}
          color={session.total_alerts > 0 ? 'text-red-600' : 'text-gray-900'}
        />
        <StatCard
          label={t('sessionDetail.avgFatigue')}
          value={`${(avgFatigue * 100).toFixed(1)}%`}
          color={fatigueColor(avgFatigue)}
        />
        <StatCard
          label={t('sessionDetail.maxFatigue')}
          value={`${(maxFatigue * 100).toFixed(1)}%`}
          color={fatigueColor(maxFatigue)}
        />
        {analytics && (
          <>
            <StatCard
              label={t('sessionDetail.perclos')}
              value={`${(analytics.avg_perclos * 100).toFixed(1)}%`}
              sub={t('sessionDetail.perclosSub')}
            />
            <StatCard
              label={t('sessionDetail.blinkRate')}
              value={`${analytics.avg_blink_rate.toFixed(1)}`}
              sub={t('sessionDetail.blinkSub')}
            />
            <StatCard label={t('sessionDetail.yawns')} value={String(analytics.yawn_count)} />
            {avgAttention !== null && (
              <StatCard
                label={t('sessionDetail.avgAttention')}
                value={avgAttention.toFixed(0)}
                sub={t('sessionDetail.attentionSub')}
                color={
                  avgAttention >= 70
                    ? 'text-green-600'
                    : avgAttention >= 40
                    ? 'text-yellow-600'
                    : 'text-red-600'
                }
              />
            )}
          </>
        )}
      </div>

      <div>
        <h4 className="text-sm font-semibold text-gray-700 mb-3">
          {t('sessionDetail.fatigueChart')}
        </h4>

        {loading && (
          <div className="flex items-center justify-center h-40 text-gray-400 text-sm">
            {t('sessionDetail.loading')}
          </div>
        )}

        {!loading && fatiguePoints.length === 0 && (
          <div className="flex items-center justify-center h-40 bg-gray-50 rounded-lg px-4">
            <p className="text-gray-400 text-sm text-center">{t('sessionDetail.noData')}</p>
          </div>
        )}

        {!loading && fatiguePoints.length > 0 && (
          <div className="min-h-[240px]">
            <Line data={chartData} options={chartOptions} />
          </div>
        )}
      </div>
    </div>
  );
};

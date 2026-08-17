/**
 * Analytics charts component
 */
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { Line, Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from 'chart.js';
import { getDateLocale } from '@/i18n';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

interface ChartsProps {
  sessionsByDay: Array<{ date: string; session_count: number }>;
  fatigueTrends: Array<{
    date: string;
    avg_fatigue_score: number;
    max_fatigue_score: number;
    avg_attention_score?: number;
  }>;
}

export const Charts = ({ sessionsByDay, fatigueTrends }: ChartsProps) => {
  const { t, i18n } = useTranslation();
  const dateLocale = getDateLocale();

  const sessionsChartData = useMemo(
    () => ({
      labels: sessionsByDay.map((item) =>
        new Date(item.date).toLocaleDateString(dateLocale)
      ),
      datasets: [
        {
          label: t('charts.sessionsLabel'),
          data: sessionsByDay.map((item) => item.session_count),
          backgroundColor: 'rgba(59, 130, 246, 0.5)',
          borderColor: 'rgb(59, 130, 246)',
          borderWidth: 2,
        },
      ],
    }),
    [sessionsByDay, dateLocale, t, i18n.language]
  );

  const sessionsChartOptions = useMemo(
    () => ({
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        legend: { position: 'top' as const },
        title: {
          display: true,
          text: t('charts.sessionsPerDay'),
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: { stepSize: 1 },
        },
      },
    }),
    [t, i18n.language]
  );

  const fatigueChartData = useMemo(
    () => ({
      labels: fatigueTrends.map((item) =>
        new Date(item.date).toLocaleDateString(dateLocale)
      ),
      datasets: [
        {
          label: t('charts.avgFatigue'),
          data: fatigueTrends.map((item) => item.avg_fatigue_score * 100),
          borderColor: 'rgb(234, 179, 8)',
          backgroundColor: 'rgba(234, 179, 8, 0.1)',
          fill: true,
          tension: 0.4,
        },
        {
          label: t('charts.maxFatigue'),
          data: fatigueTrends.map((item) => item.max_fatigue_score * 100),
          borderColor: 'rgb(239, 68, 68)',
          backgroundColor: 'rgba(239, 68, 68, 0.1)',
          fill: true,
          tension: 0.4,
        },
        {
          label: t('charts.avgAttention'),
          data: fatigueTrends.map((item) => (item.avg_attention_score ?? 0) * 100),
          borderColor: 'rgb(59, 130, 246)',
          backgroundColor: 'rgba(59, 130, 246, 0.1)',
          fill: true,
          tension: 0.4,
        },
      ],
    }),
    [fatigueTrends, dateLocale, t, i18n.language]
  );

  const fatigueChartOptions = useMemo(
    () => ({
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        legend: { position: 'top' as const },
        title: {
          display: true,
          text: t('charts.fatigueTrends'),
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          max: 100,
          ticks: {
            callback: (value: number | string) => value + '%',
          },
        },
      },
    }),
    [t, i18n.language]
  );

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div className="bg-white rounded-lg shadow p-4 sm:p-6 min-h-[240px]">
        <Bar data={sessionsChartData} options={sessionsChartOptions} />
      </div>
      <div className="bg-white rounded-lg shadow p-4 sm:p-6 min-h-[240px]">
        <Line data={fatigueChartData} options={fatigueChartOptions} />
      </div>
    </div>
  );
};

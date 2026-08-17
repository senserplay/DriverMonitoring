/**
 * Main layout component
 */
import { ReactNode } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/hooks/useAuth';
import { LanguageSwitcher } from '@/components/common/LanguageSwitcher';
import { MobileNav } from '@/components/common/MobileNav';

interface LayoutProps {
  children: ReactNode;
}

export const Layout = ({ children }: LayoutProps) => {
  const { t } = useTranslation();
  const { user, logout, isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-3 sm:py-4 gap-2">
            <div className="flex items-center gap-2 sm:gap-4 min-w-0">
              <MobileNav isAuthenticated={isAuthenticated} />
              <Link
                to="/"
                className="text-lg sm:text-2xl font-bold text-primary-600 truncate"
              >
                {t('layout.brand')}
              </Link>

              {isAuthenticated && (
                <nav className="hidden md:flex space-x-4">
                  <Link
                    to="/dashboard"
                    className="text-gray-700 hover:text-primary-600 px-3 py-2 rounded-md text-sm font-medium"
                  >
                    {t('layout.dashboard')}
                  </Link>
                  <Link
                    to="/monitoring"
                    className="text-gray-700 hover:text-primary-600 px-3 py-2 rounded-md text-sm font-medium"
                  >
                    {t('layout.monitoring')}
                  </Link>
                  <Link
                    to="/analytics"
                    className="text-gray-700 hover:text-primary-600 px-3 py-2 rounded-md text-sm font-medium"
                  >
                    {t('layout.analytics')}
                  </Link>
                </nav>
              )}
            </div>

            <div className="flex items-center gap-2 sm:gap-4 shrink-0">
              <LanguageSwitcher />
              {isAuthenticated && user ? (
                <>
                  <span className="hidden sm:inline text-sm text-gray-700 truncate max-w-[120px]">
                    {user.full_name || user.email}
                  </span>
                  <button
                    onClick={handleLogout}
                    className="bg-red-600 hover:bg-red-700 text-white px-3 py-1.5 sm:px-4 sm:py-2 rounded-md text-xs sm:text-sm font-medium"
                  >
                    {t('layout.logout')}
                  </button>
                </>
              ) : (
                <>
                  <Link
                    to="/login"
                    className="text-gray-700 hover:text-primary-600 px-2 sm:px-4 py-1.5 sm:py-2 rounded-md text-xs sm:text-sm font-medium"
                  >
                    {t('layout.login')}
                  </Link>
                  <Link
                    to="/register"
                    className="bg-primary-600 hover:bg-primary-700 text-white px-3 py-1.5 sm:px-4 sm:py-2 rounded-md text-xs sm:text-sm font-medium"
                  >
                    {t('layout.register')}
                  </Link>
                </>
              )}
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8">
        {children}
      </main>

      <footer className="bg-white border-t border-gray-200 mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <p className="text-center text-sm text-gray-500">
            {t('layout.footer', { year: 2026 })}
          </p>
        </div>
      </footer>
    </div>
  );
};

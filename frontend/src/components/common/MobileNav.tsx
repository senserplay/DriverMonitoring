/**
 * Mobile navigation drawer for screens below md breakpoint
 */
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';

interface MobileNavProps {
  isAuthenticated: boolean;
}

export const MobileNav = ({ isAuthenticated }: MobileNavProps) => {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);

  if (!isAuthenticated) return null;

  const links = [
    { to: '/dashboard', label: t('layout.dashboard') },
    { to: '/monitoring', label: t('layout.monitoring') },
    { to: '/analytics', label: t('layout.analytics') },
  ];

  const close = () => setOpen(false);

  return (
    <div className="md:hidden">
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="p-2 rounded-md text-gray-700 hover:bg-gray-100"
        aria-label={t('layout.openMenu')}
        aria-expanded={open}
      >
        <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M4 6h16M4 12h16M4 18h16"
          />
        </svg>
      </button>

      {open && (
        <>
          <div
            className="fixed inset-0 z-40 bg-black/40"
            onClick={close}
            aria-hidden
          />
          <nav
            className="fixed top-0 left-0 z-50 h-full w-64 bg-white shadow-lg flex flex-col"
            aria-label={t('layout.openMenu')}
          >
            <div className="flex items-center justify-between px-4 py-4 border-b border-gray-200">
              <span className="font-bold text-primary-600">{t('layout.brand')}</span>
              <button
                type="button"
                onClick={close}
                className="p-2 rounded-md text-gray-500 hover:bg-gray-100"
                aria-label={t('layout.closeMenu')}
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
            <div className="flex flex-col p-4 space-y-1">
              {links.map((link) => (
                <Link
                  key={link.to}
                  to={link.to}
                  onClick={close}
                  className="text-gray-700 hover:text-primary-600 hover:bg-gray-50 px-3 py-3 rounded-md text-base font-medium"
                >
                  {link.label}
                </Link>
              ))}
            </div>
          </nav>
        </>
      )}
    </div>
  );
};

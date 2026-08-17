/**
 * RU / EN language toggle
 */
import { useTranslation } from 'react-i18next';

export const LanguageSwitcher = () => {
  const { i18n, t } = useTranslation();

  const setLanguage = (lng: 'ru' | 'en') => {
    if (i18n.language !== lng) {
      i18n.changeLanguage(lng);
    }
  };

  const current = i18n.language.startsWith('en') ? 'en' : 'ru';

  return (
    <div
      className="flex items-center rounded-md border border-gray-300 overflow-hidden text-xs font-medium"
      role="group"
      aria-label={t('layout.language')}
    >
      <button
        type="button"
        onClick={() => setLanguage('ru')}
        className={`px-2.5 py-1.5 transition-colors ${
          current === 'ru'
            ? 'bg-primary-600 text-white'
            : 'bg-white text-gray-600 hover:bg-gray-50'
        }`}
      >
        RU
      </button>
      <button
        type="button"
        onClick={() => setLanguage('en')}
        className={`px-2.5 py-1.5 transition-colors ${
          current === 'en'
            ? 'bg-primary-600 text-white'
            : 'bg-white text-gray-600 hover:bg-gray-50'
        }`}
      >
        EN
      </button>
    </div>
  );
};

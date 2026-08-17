import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import ru from '@/locales/ru.json';
import en from '@/locales/en.json';

const STORAGE_KEY = 'locale';

const savedLocale = localStorage.getItem(STORAGE_KEY);
const initialLocale = savedLocale === 'en' || savedLocale === 'ru' ? savedLocale : 'ru';

document.documentElement.lang = initialLocale;

i18n.use(initReactI18next).init({
  resources: {
    ru: { translation: ru },
    en: { translation: en },
  },
  lng: initialLocale,
  fallbackLng: 'ru',
  interpolation: {
    escapeValue: false,
  },
});

i18n.on('languageChanged', (lng) => {
  localStorage.setItem(STORAGE_KEY, lng);
  document.documentElement.lang = lng;
});

export const getDateLocale = (): string =>
  i18n.language === 'en' ? 'en-US' : 'ru-RU';

export default i18n;

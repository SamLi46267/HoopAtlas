import { Explanation } from './InfoTip';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { ArrowLeftRight } from 'lucide-react';
import { useLang } from '../i18n/LanguageContext';

export function TableScroll({ label, children }: { label: string; children: ReactNode }) {
  const { t } = useLang();
  const scroller = useRef<HTMLDivElement>(null);
  const [overflow, setOverflow] = useState(false);

  useEffect(() => {
    const element = scroller.current;
    if (!element) return;
    const check = () => setOverflow(element.scrollWidth > element.clientWidth + 1);
    const observer = new ResizeObserver(check);
    observer.observe(element);
    const table = element.querySelector('table');
    if (table) observer.observe(table);
    check();
    return () => observer.disconnect();
  }, []);

  return (
    <>
      {overflow && (
        <Explanation label={t('Wide tables', '宽表格')} className="table-hint">
          <ArrowLeftRight className="w-3.5 h-3.5 text-cyan-400" aria-hidden="true" />
          {t('Scroll sideways for more stats · First column stays pinned', '左右滚动查看更多 · 首列固定')}
        </Explanation>
      )}
      <div ref={scroller} className="table-scroll" role="region" aria-label={label} tabIndex={overflow ? 0 : -1}>
        {children}
      </div>
    </>
  );
}

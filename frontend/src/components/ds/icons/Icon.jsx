import React from 'react';

export function Icon({ name, size = 18, color = 'currentColor', strokeWidth = 2, style }) {
  const ref = React.useRef(null);
  React.useEffect(() => {
    if (window.lucide && ref.current) {
      ref.current.innerHTML = '';
      const el = document.createElement('i');
      el.setAttribute('data-lucide', name);
      ref.current.appendChild(el);
      window.lucide.createIcons({ icons: window.lucide.icons, nameAttr: 'data-lucide', root: ref.current });
    }
  }, [name]);
  return React.createElement('span', {
    ref,
    style: { display: 'inline-flex', width: size, height: size, color, lineHeight: 0, ...style },
    'data-icon-fallback': name
  });
}

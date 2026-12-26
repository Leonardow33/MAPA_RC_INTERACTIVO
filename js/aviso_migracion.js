/* Aviso de migración a la plataforma oficial (desde el 26-dic-2026).
 * Lo cargan todas las páginas del sitio en el <head>. Tapa la página completa y no se puede
 * cerrar: los datos ya no se actualizan y no deben usarse cifras viejas.
 * Para quitarlo en todo el sitio: AVISO_MIGRACION_ACTIVO = false. */
(function () {
  var AVISO_MIGRACION_ACTIVO = true;
  if (!AVISO_MIGRACION_ACTIVO) return;

  var css =
    /* Oscurece al instante, antes de que exista el <body>, para que no se vean los datos */
    'html::after{content:"";position:fixed;inset:0;background:rgba(12,8,32,.88);z-index:2147483646}' +
    'html,body{overflow:hidden!important}' +
    '#aviso-migracion{position:fixed;inset:0;z-index:2147483647;display:flex;align-items:center;justify-content:center;' +
      'padding:20px;box-sizing:border-box;background:rgba(12,8,32,.6);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);' +
      'font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;-webkit-user-select:none;user-select:none}' +
    '#aviso-migracion *{box-sizing:border-box}' +
    '#aviso-migracion .am-card{width:min(560px,100%);max-height:100%;overflow:auto;border-radius:22px;text-align:center;' +
      'background:#fff;box-shadow:0 30px 80px rgba(0,0,0,.55);border:4px solid #F59E0B;animation:am-in .35s ease-out}' +
    '#aviso-migracion .am-top{padding:26px 22px 20px;border-radius:17px 17px 0 0;' +
      'background:repeating-linear-gradient(135deg,#F59E0B 0 22px,#111827 22px 44px)}' +
    '#aviso-migracion .am-icon{display:inline-flex;align-items:center;justify-content:center;width:84px;height:84px;' +
      'border-radius:50%;background:#fff;font-size:46px;line-height:1;box-shadow:0 6px 18px rgba(0,0,0,.35)}' +
    '#aviso-migracion .am-body{padding:24px 26px 28px}' +
    '#aviso-migracion .am-tag{display:inline-block;margin-bottom:12px;padding:5px 14px;border-radius:999px;' +
      'background:#DC2626;color:#fff;font-size:13px;font-weight:800;letter-spacing:.12em;text-transform:uppercase}' +
    '#aviso-migracion h1{margin:0 0 14px;color:#111827;font-size:clamp(24px,6vw,34px);line-height:1.15;font-weight:900;text-transform:uppercase}' +
    '#aviso-migracion h1 span{color:#D97706}' +
    '#aviso-migracion .am-stop{margin:0 0 18px;padding:12px 14px;border-radius:12px;background:#FEF2F2;border:2px solid #FCA5A5;' +
      'color:#B91C1C;font-size:clamp(17px,4.4vw,21px);font-weight:800;line-height:1.3}' +
    '#aviso-migracion .am-contact{margin:0;color:#1F2937;font-size:clamp(16px,4.2vw,19px);font-weight:600;line-height:1.45}' +
    '#aviso-migracion .am-contact b{color:#111827;font-weight:900}' +
    '@keyframes am-in{from{opacity:0;transform:translateY(14px) scale(.97)}to{opacity:1;transform:none}}';

  var style = document.createElement('style');
  style.id = 'aviso-migracion-css';
  style.textContent = css;
  (document.head || document.documentElement).appendChild(style);

  var html =
    '<div class="am-card" role="alertdialog" aria-modal="true" aria-labelledby="am-titulo" aria-describedby="am-texto">' +
      '<div class="am-top"><span class="am-icon" aria-hidden="true">🚧</span></div>' +
      '<div class="am-body">' +
        '<div class="am-tag">Aviso importante</div>' +
        '<h1 id="am-titulo">Estamos migrando a una <span>plataforma oficial</span></h1>' +
        '<p class="am-stop" id="am-texto">Los datos de este aplicativo ya no se actualizarán.</p>' +
        '<p class="am-contact">Por favor, comunícate con tu <b>supervisor</b> y/o <b>jefe directo</b>.</p>' +
      '</div>' +
    '</div>';

  function mostrar() {
    if (document.getElementById('aviso-migracion')) return;
    var ov = document.createElement('div');
    ov.id = 'aviso-migracion';
    ov.innerHTML = html;
    // Nada de lo que está detrás responde a clics, teclas ni scroll
    ['click', 'mousedown', 'touchstart', 'wheel', 'contextmenu'].forEach(function (ev) {
      ov.addEventListener(ev, function (e) { e.stopPropagation(); if (ev !== 'touchstart') e.preventDefault(); }, { passive: false });
    });
    document.body.appendChild(ov);
    if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
  }
  document.addEventListener('keydown', function (e) {
    if (document.getElementById('aviso-migracion')) { e.stopPropagation(); e.preventDefault(); }
  }, true);

  if (document.body) mostrar();
  else document.addEventListener('DOMContentLoaded', mostrar);
  // Si alguna página vuelve a pintar el <body>, el aviso se repone
  window.addEventListener('load', function () {
    mostrar();
    new MutationObserver(function () { mostrar(); }).observe(document.body, { childList: true });
  });
})();

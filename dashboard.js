let paginaActual = 1;
const LIMIT = 10;
let buscarTimer = null;
const fAnio = document.getElementById('f-anio');
const fMes = document.getElementById('f-mes');
const fCiudad = document.getElementById('f-ciudad');
const fCategoria = document.getElementById('f-categoria');

function parametros() {
  const p = new URLSearchParams();
  if (fAnio.value) p.set('anio', fAnio.value);
  if (fMes.value) p.set('mes', fMes.value);
  if (fCiudad.value) p.set('ciudad', fCiudad.value);
  if (fCategoria.value) p.set('categoria', fCategoria.value);
  return p;
}

let chartTendencia, chartSedes, chartTop5, chartTrimestre;

function crearGraficos() {
  chartTendencia = new Chart(document.getElementById('chart-tendencia'), {
    type: 'line',
    data: { labels: [], datasets: [{ label: 'Ingresos (USD)', data: [], borderColor: '#7c3aed', backgroundColor: 'rgba(124,58,237,.15)', fill: true, tension: .35, pointRadius: 3 }] },
    options: { responsive: true, plugins: { legend: { display: false } } }
  });
  chartSedes = new Chart(document.getElementById('chart-sedes'), {
    type: 'bar',
    data: { labels: [], datasets: [{ label: 'Ingresos (USD)', data: [], backgroundColor: '#6366f1', borderRadius: 6 }] },
    options: { responsive: true, plugins: { legend: { display: false } } }
  });
  chartTop5 = new Chart(document.getElementById('chart-top5'), {
    type: 'doughnut',
    data: { labels: [], datasets: [{ data: [], backgroundColor: ['#6366f1','#22c55e','#f59e0b','#ef4444','#06b6d4'], borderWidth: 0 }] },
    options: { responsive: true, plugins: { legend: { position: 'bottom' } }, cutout: '55%' }
  });
  chartTrimestre = new Chart(document.getElementById('chart-trimestre'), {
    type: 'bar',
    data: { labels: [], datasets: [
      { label: 'Programacion', data: [], backgroundColor: '#6366f1', stack: 's' },
      { label: 'Datos',        data: [], backgroundColor: '#22c55e', stack: 's' },
      { label: 'Diseno',       data: [], backgroundColor: '#f59e0b', stack: 's' }
    ]},
    options: { responsive: true, plugins: { legend: { position: 'bottom' } },
               scales: { x: { stacked: true }, y: { stacked: true } } }
  });
}

async function cargarTodo() {
  const qs = parametros().toString();
  const q = qs ? '?' + qs : '';
  const [kpis, tend, sed, top, trim] = await Promise.all([
    fetch('/api/kpis' + q).then(r => r.json()),
    fetch('/api/tendencia' + q).then(r => r.json()),
    fetch('/api/sedes' + q).then(r => r.json()),
    fetch('/api/top5' + q).then(r => r.json()),
    fetch('/api/horas_trimestre' + q).then(r => r.json())
  ]);
  document.getElementById('kpi-completadas').textContent = kpis.completadas.toLocaleString();
  document.getElementById('kpi-ingresos').textContent = '$' + kpis.ingresos.toLocaleString(undefined, {minimumFractionDigits: 2});
  document.getElementById('kpi-margen').textContent = '$' + kpis.margen.toLocaleString(undefined, {minimumFractionDigits: 2});
  document.getElementById('kpi-cancelaciones').textContent = kpis.pct_cancelaciones.toFixed(2) + '%';

  chartTendencia.data.labels = tend.labels; chartTendencia.data.datasets[0].data = tend.values; chartTendencia.update();
  chartSedes.data.labels = sed.labels; chartSedes.data.datasets[0].data = sed.values; chartSedes.update();
  chartTop5.data.labels = top.labels; chartTop5.data.datasets[0].data = top.values; chartTop5.update();

  const tUnicos = [...new Set(trim.map(t => t.trimestre))].sort();
  const areas = ['Programacion', 'Datos', 'Diseno'];
  chartTrimestre.data.labels = tUnicos;
  areas.forEach((a, i) => {
    chartTrimestre.data.datasets[i].data = tUnicos.map(tr => {
      const f = trim.find(x => x.trimestre === tr && x.area === a);
      return f ? Number(f.horas) : 0;
    });
  });
  chartTrimestre.update();

  const totales = {};
  trim.forEach(t => { totales[t.area] = (totales[t.area] || 0) + Number(t.horas); });
  const ganador = Object.entries(totales).sort((a,b) => b[1]-a[1])[0];
  if (ganador) {
    const totalGen = Object.values(totales).reduce((a,b) => a+b, 0);
    const pct = ((ganador[1] / totalGen) * 100).toFixed(1);
    document.getElementById('respuesta-area').textContent =
      'El area que acumula mas horas de formacion por trimestre es: ' + ganador[0] +
      ' (' + ganador[1].toLocaleString() + ' horas, ' + pct + '% del total).';
    document.getElementById('respuesta-decision').textContent =
      'Priorizar la apertura de nuevos horarios y sedes para ' + ganador[0] +
      ' el proximo trimestre, replicando el modelo en las areas con menor participacion.';
  }
}

async function cargarTabla() {
  const p = parametros();
  p.set('page', paginaActual); p.set('limit', LIMIT);
  const q = document.getElementById('buscador').value.trim();
  if (q) p.set('q', q);
  const data = await fetch('/api/registros?' + p.toString()).then(r => r.json());
  const tbody = document.getElementById('tbody-registros');
  tbody.innerHTML = '';
  data.rows.forEach(r => {
    const tr = document.createElement('tr');
    const cls = r.estado === 'Completada' ? 'estado-completada' : 'estado-cancelada';
    tr.innerHTML = '<td>' + r.id + '</td><td>' + r.fecha + '</td><td>' + r.participante + '</td>' +
      '<td>' + r.curso + '</td><td>' + r.categoria + '</td><td>' + r.ciudad + '</td><td>' + r.horas + '</td>' +
      '<td class="' + cls + '">' + r.estado + '</td><td>$' + Number(r.importe).toFixed(2) + '</td>';
    tbody.appendChild(tr);
  });
  document.getElementById('info-pagina').textContent =
    'Pagina ' + data.page + ' de ' + (data.pages || 1) + ' (' + data.total + ' registros)';
  document.getElementById('btn-prev').disabled = data.page <= 1;
  document.getElementById('btn-next').disabled = data.page >= data.pages;
}

document.getElementById('btn-prev').onclick = () => { paginaActual--; cargarTabla(); };
document.getElementById('btn-next').onclick = () => { paginaActual++; cargarTabla(); };

document.getElementById('buscador').addEventListener('input', () => {
  clearTimeout(buscarTimer);
  buscarTimer = setTimeout(() => { paginaActual = 1; cargarTabla(); }, 350);
});

[fAnio, fMes, fCiudad, fCategoria].forEach(sel => {
  sel.addEventListener('change', () => {
    paginaActual = 1;
    cargarTodo();
    cargarTabla();
  });
});

document.getElementById('btn-limpiar').onclick = () => {
  fAnio.value = ''; fMes.value = ''; fCiudad.value = ''; fCategoria.value = '';
  paginaActual = 1;
  cargarTodo(); cargarTabla();
};

document.getElementById('btn-export').onclick = () => {
  const qs = parametros().toString();
  window.location = '/api/export/csv' + (qs ? '?' + qs : '');
};
document.getElementById('btn-pdf').onclick = () => window.print();

async function init() {
  const op = await fetch('/api/filtros_opciones').then(r => r.json());
  op.anios.forEach(a => fAnio.insertAdjacentHTML('beforeend', '<option value="' + a + '">' + a + '</option>'));
  op.ciudades.forEach(c => fCiudad.insertAdjacentHTML('beforeend', '<option value="' + c + '">' + c + '</option>'));
  op.categorias.forEach(c => fCategoria.insertAdjacentHTML('beforeend', '<option value="' + c + '">' + c + '</option>'));
  crearGraficos();
  await cargarTodo();
  await cargarTabla();
}
init();
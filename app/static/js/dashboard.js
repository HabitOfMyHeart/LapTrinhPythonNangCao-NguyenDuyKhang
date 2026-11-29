const canvas = document.querySelector('#status-chart');
const statusLabels = {pending: 'Chờ duyệt', approved: 'Đã duyệt', rejected: 'Từ chối', hidden: 'Đã ẩn'};
const statusColors = {pending: '#d9a441', approved: '#1d4ed8', rejected: '#c22a2a', hidden: '#5f6b7c'};

if (canvas && window.Chart) {
  const keys = JSON.parse(canvas.dataset.labels);
  const values = JSON.parse(canvas.dataset.values);
  const total = values.reduce((sum, value) => sum + value, 0);

  const centerText = {
    id: 'centerText',
    afterDraw(chart) {
      const {ctx, chartArea} = chart;
      if (!chartArea) return;
      const x = (chartArea.left + chartArea.right) / 2;
      const y = (chartArea.top + chartArea.bottom) / 2;
      ctx.save();
      ctx.textAlign = 'center';
      ctx.fillStyle = '#101824';
      ctx.font = '600 38px "Bahnschrift", "Segoe UI", Arial, sans-serif';
      ctx.fillText(String(total), x, y + 6);
      ctx.fillStyle = '#435164';
      ctx.font = '600 13px "Cascadia Mono", Consolas, monospace';
      ctx.fillText('HỌC LIỆU', x, y + 28);
      ctx.restore();
    }
  };

  new Chart(canvas, {
    type: 'doughnut',
    data: {
      labels: keys.map((key) => statusLabels[key] || key),
      datasets: [{
        data: values,
        backgroundColor: keys.map((key) => statusColors[key] || '#5f6b7c'),
        borderWidth: keys.length > 1 ? 5 : 0,
        borderColor: '#ffffff',
        hoverOffset: 5
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '72%',
      plugins: {
        legend: {display: false},
        tooltip: {
          backgroundColor: '#101824',
          padding: 14,
          titleFont: {family: '"Segoe UI", Arial, sans-serif', size: 15, weight: '600'},
          bodyFont: {family: '"Segoe UI", Arial, sans-serif', size: 15},
          displayColors: false
        }
      }
    },
    plugins: [centerText]
  });
}

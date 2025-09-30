function updateAction() {
  const selected = document.querySelector('input[name="search_type"]:checked');
  const form = document.getElementById('searchForm');
  const queryInput = document.getElementById('query');

  if (selected && form && queryInput) {
    if (selected.value === 'artist') {
      form.action = '/search/artist';
      queryInput.placeholder = 'アーティスト名を入力';
    } else {
      form.action = '/search/song';
      queryInput.placeholder = '曲名を入力';
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  updateAction(); // 初期表示時に設定
  document.querySelectorAll('input[name="search_type"]').forEach(radio => {
    radio.addEventListener('change', updateAction);
  });
});

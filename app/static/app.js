const form = document.getElementById('gen-form');
const result = document.getElementById('result');
const sampleList = document.getElementById('sample-list');
const languageSel = document.getElementById('language');

const KO = '\uac00\ub098\ub2e4\ub77c\ub9c8\ubc14\uc0ac\uc544\uc790\uce74\ud0c0\ud30c\ud558\ud55c'.split('');
const EN = 'aehnorstAHOT'.split('');

const REQUIRED = {
  en: EN,
  ko: KO,
  both: [...EN, ...KO],
};

function codepointLabel(ch) {
  return `U+${ch.codePointAt(0).toString(16).toUpperCase()}`;
}

function renderSampleInputs() {
  const chars = REQUIRED[languageSel.value];
  sampleList.innerHTML = '';

  chars.forEach((ch, idx) => {
    const item = document.createElement('div');
    item.className = 'sample-item';

    const label = document.createElement('label');
    label.textContent = `${idx + 1}. ${ch} (${codepointLabel(ch)})`;

    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'image/*';
    input.required = true;
    input.dataset.char = ch;

    item.appendChild(label);
    item.appendChild(input);
    sampleList.appendChild(item);
  });
}

languageSel.addEventListener('change', renderSampleInputs);
renderSampleInputs();

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  result.textContent = '생성 중...';

  const inputs = [...sampleList.querySelectorAll('input[type="file"]')];
  const missing = inputs.filter((inp) => !inp.files || inp.files.length === 0);
  if (missing.length > 0) {
    result.textContent = `오류: ${missing.length}개 문자의 이미지가 비어 있습니다.`;
    return;
  }

  const formData = new FormData();
  formData.append('language', languageSel.value);
  formData.append('charset_level', document.getElementById('charset_level').value);
  formData.append('family_name', document.getElementById('family_name').value);

  const chars = inputs.map((inp) => inp.dataset.char).join('');
  formData.append('chars', chars);

  inputs.forEach((inp) => {
    formData.append('files', inp.files[0]);
  });

  try {
    const res = await fetch('/api/generate', {
      method: 'POST',
      body: formData,
    });

    const json = await res.json();
    if (!res.ok) {
      result.textContent = JSON.stringify(json, null, 2);
      return;
    }

    result.innerHTML = `
      <p>완료: ${json.family_name}</p>
      <p>생성 범위: ${json.charset_level}</p>
      <p>생성 글리프 수: ${json.glyph_count}</p>
      <p>스타일: ${JSON.stringify(json.style)}</p>
      <p><a href="${json.download_url}">TTF 다운로드</a></p>
    `;
  } catch (err) {
    result.textContent = `요청 실패: ${err}`;
  }
});

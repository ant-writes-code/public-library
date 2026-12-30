// Keep the links available when scripts are disabled. CSS shows the compact
// control only on narrow screens, so resizing never requires a second URL.
const downloads = document.querySelector('.download-toggle')
if (downloads) {
  downloads.addEventListener('click', () => {
    downloads.setAttribute('aria-expanded', String(downloads.getAttribute('aria-expanded') !== 'true'))
  })
  downloads.hidden = false
}

const choices = document.querySelector('.choices')
const buttons = [...choices.querySelectorAll('button')]

function show(selected) {
  for (const button of buttons) {
    const id = button.getAttribute('aria-controls')
    button.setAttribute('aria-pressed', String(button === selected))
    document.getElementById(id).hidden = button !== selected
  }
}

for (const button of buttons) button.addEventListener('click', () => show(button))
show(buttons[0])
choices.hidden = false

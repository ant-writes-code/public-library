const choices = document.querySelector('.choices')
const buttons = [...choices.querySelectorAll('button')]

function show(selected) {
  for (const button of buttons) {
    const id = button.getAttribute('aria-controls')
    button.setAttribute('aria-pressed', String(button === selected))
    document.getElementById(id).hidden = button !== selected
    document.querySelector('[data-for="' + id + '"]').hidden = button !== selected
  }
}

for (const button of buttons) button.addEventListener('click', () => show(button))
show(buttons[0])
choices.hidden = false

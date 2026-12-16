const controls = [...document.querySelectorAll('.steps button')]
const screens = [...document.querySelectorAll('#demo img')]
const caption = document.createElement("div")
caption.className = "step-copy"
caption.setAttribute("aria-live","polite")
document.querySelector(".walk").append(caption)
function selectStep(index) {
  caption.replaceChildren(controls[index].querySelector("span").cloneNode(true))
  controls.forEach((button,i) => {
    button.setAttribute('aria-pressed', String(index === i))
    screens[i].hidden = index !== i
  })
}
controls.forEach((button, i) => {
  button.addEventListener('click', () => selectStep(i))
  button.addEventListener('keydown', event => {
    const move = { ArrowDown: 1, ArrowUp: -1 }[event.key]
    if (!move) return
    event.preventDefault()
    const next = (i+move+controls.length)%controls.length
    controls[next].focus()
    selectStep(next)
  })
})
document.querySelector('.tour').classList.add('interactive')
selectStep(0)

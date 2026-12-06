// Embeddable booking widget (F079). Paste on any website:
//   <script src="https://YOUR-SITE/assets/frappe_rental/js/rental_embed.js" data-item="ITEM-CODE"></script>
// Optional: data-width, data-lang. The frame grows to fit the booking form.
;(function () {
  var script = document.currentScript
  if (!script) return
  var origin = new URL(script.src, location.href).origin
  var frame = document.createElement('iframe')
  var params = new URLSearchParams()
  if (script.dataset.item) params.set('item', script.dataset.item)
  frame.src = origin + '/rental/embed' + (params.toString() ? '?' + params : '')
  frame.title = script.dataset.title || 'Book online'
  frame.loading = 'lazy'
  frame.style.cssText = 'width:' + (script.dataset.width || '100%') + ';min-height:480px;border:0;display:block'
  script.parentNode.insertBefore(frame, script.nextSibling)
  window.addEventListener('message', function (e) {
    if (e.origin !== origin || e.source !== frame.contentWindow) return
    if (e.data && e.data.type === 'rental-embed-height' && e.data.height > 0) frame.style.height = e.data.height + 'px'
  })
})()

document.addEventListener('DOMContentLoaded', function() {
  document.querySelectorAll('.alert-dismissible').forEach(function(a) {
    setTimeout(function() {
      var b = a.querySelector('.btn-close');
      if (b) b.click();
    }, 5000);
  });
});

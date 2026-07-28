document.addEventListener('DOMContentLoaded',function(){
  var f=document.getElementById('loginForm');
  if(f){
    f.addEventListener('submit',function(e){
      var em=this.querySelector('input[name="email"]');
      var pw=this.querySelector('input[name="password"]');
      if(!em.value.trim()){e.preventDefault();alert('Ingresa tu correo');em.focus();return}
      if(!pw.value.trim()){e.preventDefault();alert('Ingresa tu contraseña');pw.focus();return}
    });
  }
  var r=document.getElementById('registerForm');
  if(r){
    r.addEventListener('submit',function(e){
      var pw=this.querySelector('input[name="password"]');
      var cf=this.querySelector('input[name="confirm"]');
      if(pw.value!==cf.value){e.preventDefault();alert('Las contraseñas no coinciden');cf.focus();return}
    });
  }
});

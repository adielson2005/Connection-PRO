document.addEventListener('DOMContentLoaded', function () {
  // Encontra todos os botões de visualização de senha
  const passwordToggles = document.querySelectorAll('.password-toggle-btn');

  passwordToggles.forEach(toggle => {
    toggle.addEventListener('click', function () {
      // Encontra o campo de senha associado ao botão
      // O 'data-target' no botão deve corresponder ao 'id' do input
      const targetInput = document.querySelector(this.dataset.target);

      if (targetInput) {
        // Alterna o tipo do input
        const type = targetInput.getAttribute('type') === 'password' ? 'text' : 'password';
        targetInput.setAttribute('type', type);

        // Alterna o ícone dentro do botão
        const icon = this.querySelector('i');
        icon.classList.toggle('bi-eye');
        icon.classList.toggle('bi-eye-slash');
      }
    });
  });
});
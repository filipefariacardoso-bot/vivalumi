# CuidarBem Pediatria - Aplicativo Web

## 📱 Sobre o Aplicativo

O **CuidarBem Pediatria** é um aplicativo web completo desenvolvido para melhorar a experiência de famílias e pacientes antes, durante e após consultas médicas pediátricas. Com design lúdico e intuitivo, o aplicativo oferece uma experiência acolhedora para pais e responsáveis.

## ✨ Funcionalidades Principais

### 1. **Autenticação de Usuários**
- Login e cadastro de responsáveis
- Armazenamento seguro de informações da família

### 2. **Questionário Preliminar**
- Formulário em etapas para coleta de informações médicas
- Perguntas sobre saúde prévia, queixa principal e história da moléstia
- Seção específica para recém-nascidos e bebês
- Validação de campos obrigatórios

### 3. **Serviços da Clínica**
- **Consultas Especializadas:**
  - Consulta Pediátrica
  - Puericultura
  - Neonatologia
  - Alergologia Pediátrica

- **Procedimentos:**
  - Vacinação
  - Teste do Pezinho
  - Teste do Olhinho
  - Nebulização

### 4. **Cartilha Informativa**
Guia completo dividido em três seções:
- **Antes da Consulta:** O que levar, preparação, alimentação
- **Durante a Consulta:** Como se comportar, informações importantes
- **Depois da Consulta:** Prescrições, acompanhamento, quando retornar

### 5. **Localização**
- Mapa interativo com a localização da clínica
- Endereço completo e informações de contato
- Botão para obter direções via Google Maps
- Horário de atendimento

### 6. **Sistema de Pagamento**
- Pagamento via PIX com QR Code
- Chave PIX: 068.695.456-42
- Lista de preços dos serviços
- Instruções de pagamento passo a passo

### 7. **Parceiros**
Contatos diretos via QR Code para:
- Laboratório Parceiro
- Farmácia de Manipulação
- Centro de Imagem
- Pesquisa de Satisfação

### 8. **Perfil do Paciente**
- Informações da família
- Histórico de consultas
- Status de agendamentos (agendada/concluída)

### 9. **Notificações**
- Lembretes de consultas próximas
- Alertas para preencher questionário
- Avisos importantes

### 10. **Pesquisa de Satisfação**
- Avaliação por estrelas
- Feedback sobre experiência
- Sugestões de melhoria

## 🎨 Design

O aplicativo segue um **design lúdico e acolhedor** com:
- **Cores Pastéis:** Rosa bebê (#FAD1E2), Azul claro (#CDE5F8), Amarelo suave (#FBF0D0), Verde menta (#D8EFE9)
- **Tipografia:** Fonte Baloo 2 (arredondada e amigável)
- **Componentes:** Cards com bordas arredondadas, sombras suaves
- **Ícones:** SVG personalizados para interface profissional
- **Responsivo:** Adaptado para desktop, tablet e mobile

## 🚀 Como Usar

### Acessar o Aplicativo

1. **Página de Login** (`index.html`)
   - Abra o arquivo no navegador
   - Faça login ou cadastre-se
   - Preencha os dados da família

2. **Dashboard Principal** (`app.html`)
   - Visualize próximas consultas
   - Acesse todas as funcionalidades pelo menu lateral
   - Em dispositivos móveis, use a navegação inferior

### Navegação

**Desktop:**
- Use o menu lateral esquerdo para navegar entre seções

**Mobile:**
- Use a barra de navegação inferior com 4 ícones principais:
  - Início
  - Serviços
  - Questionário
  - Perfil

## 📂 Estrutura de Arquivos

```
/
├── index.html          # Página de login/cadastro
├── app.html            # Aplicativo principal
├── styles.css          # Estilos completos
├── auth.js             # Lógica de autenticação
├── app.js              # Lógica principal do app
└── README.md           # Esta documentação
```

## 🔧 Tecnologias Utilizadas

- **HTML5** - Estrutura semântica
- **CSS3** - Estilos modernos com variáveis CSS
- **JavaScript (Vanilla)** - Funcionalidades interativas
- **Leaflet.js** - Mapas interativos
- **QRCode.js** - Geração de QR Codes
- **LocalStorage** - Armazenamento local de dados

## 📍 Informações da Clínica

**Endereço:**
Avenida Artemia Postes, 8220
Bairro Sim, Feira de Santana - BA
CEP: 44085-370

**Contato:**
Telefone: (75) 99939-3940

**Horário de Atendimento:**
Segunda a Sexta: 8h às 18h
Sábado: 8h às 12h

**PIX para Pagamento:**
CPF: 068.695.456-42

## 💡 Recursos Especiais

### QR Codes Automáticos
O aplicativo gera automaticamente QR Codes para:
- Pagamento via PIX
- Contatos de parceiros (laboratório, farmácia, centro de imagem)
- Pesquisa de satisfação

### Formulário Inteligente
- Navegação por etapas (4 passos)
- Validação de campos em tempo real
- Indicadores visuais de progresso
- Máscaras automáticas (telefone, data)

### Experiência Mobile-First
- Interface totalmente responsiva
- Touch-friendly (botões e áreas de toque amplas)
- Navegação otimizada para uso com uma mão
- Performance otimizada

## 🔐 Segurança e Privacidade

**Nota:** Esta é uma versão demonstrativa. Para uso em produção:
- Implemente autenticação real com backend
- Use HTTPS para todas as comunicações
- Criptografe dados sensíveis
- Implemente validação server-side
- Configure CORS adequadamente
- Use sistema de gerenciamento de sessões seguro

## 🎯 Próximos Passos (Sugestões)

Para transformar em aplicativo completo:
1. **Backend:** Desenvolver API REST para armazenamento de dados
2. **Banco de Dados:** MySQL/PostgreSQL para dados persistentes
3. **Autenticação:** JWT tokens para segurança
4. **Notificações Push:** Sistema de lembretes automáticos
5. **PWA:** Converter em Progressive Web App instalável
6. **Integração de Pagamento:** API de pagamento real
7. **Sistema de Agendamento:** Calendário interativo
8. **Chat/Suporte:** Atendimento online

## 📱 Compatibilidade

- ✅ Chrome 90+
- ✅ Firefox 88+
- ✅ Safari 14+
- ✅ Edge 90+
- ✅ Navegadores móveis (iOS Safari, Chrome Mobile)

## 🤝 Suporte

Para dúvidas ou sugestões sobre o aplicativo:
- Telefone: (75) 99939-3940
- Use a pesquisa de satisfação integrada no app

---

**Desenvolvido com ❤️ para CuidarBem Pediatria**
*Cuidado e carinho para seu pequeno*

"""Brazilian Portuguese handbook copy."""

LANG = "pt-BR"
LANG_NAME = "Português"
PREFIX = "/pt-br/docs/"
HOME = "/pt-br/"
HANDBOOK = "Manual"
DESCRIPTION = "Configure o Helseark no seu agente, confira rascunhos na fonte e consulte os registros que você aprovar."
START = "Primeira vez no Helseark?"
START_DESCRIPTION = "Acompanhe um resultado fictício do CSV original até um rascunho que você pode conferir."
SKIP = "Pular para o conteúdo"
MAIN_NAV = "Navegação do site"
DOC_NAV = "Tópicos do manual"
BREADCRUMB = "Caminho da página"
SUPPORT = "Ajuda"
SECURITY = "Política de segurança"
LICENSE = "Licença MIT"

SECTIONS = {
    "tutorials": ("Tutoriais", "Aprenda na prática com um laudo fictício."),
    "how-to": ("Guias práticos", "Instale a skill, organize um laudo e trabalhe com registros revisados."),
    "reference": ("Referência", "Consulte recursos FHIR, esquemas, ferramentas opcionais e terminologia."),
    "explanation": ("Explicações", "Entenda o que as evidências, a revisão e as pastas privadas protegem."),
}

DIAGRAMS = {
    "quantity": (
        "Como o resultado da fonte aparece no FHIR",
        "O sinal de menor vai para comparator, 0,050 vira o número JSON 0.050 e mg/L permanece no campo unit.",
        (("<", 'comparator: "<"'), ("0,050", "value: 0.050"), ("mg/L", 'unit: "mg/L"')),
    ),
    "review-flow": (
        "Da fonte ao registro aceito",
        "Preserve o original. Prepare um rascunho separado com citações. Após a aprovação humana dos arquivos finais, copie-os para a pasta de registros aceitos.",
        ("Fonte preservada", "Rascunho com citações", "Aprovação humana explícita", "Cópia aceita + decisão"),
    ),
    "correction": (
        "Como uma correção revisada entra no histórico",
        "A primeira versão aceita e a decisão correspondente ficam preservadas. Após a aprovação do rascunho de substituição, a nova versão passa a valer nas consultas atuais.",
        ("Primeira versão aceita", "Rascunho de substituição + revisão", "Nova versão aceita"),
    ),
}

ARTICLES = {
    "first-record": (
        "Revise seu primeiro rascunho",
        "Pratique com o CSV fictício de Alex Example e confira de onde veio um resultado.",
        """
<p><a href="doc:how-to/install">Instale a skill</a> e crie uma pasta de prática fora da instalação.</p>
<h2>1. Confira a pessoa</h2>
<p>Salve o <a href="repo:blob/main/skills/helseark/examples/profile.fhir.json">perfil de Alex</a> e o <a href="repo:blob/main/skills/helseark/examples/sources/source.csv">CSV fictício</a> nessa pasta. Indique os caminhos ao agente.</p>
<pre><code>Use o Helseark apenas com este perfil e este CSV.
Mostre o perfil e a quem pertence o laudo antes de prosseguir.
Preserve o original e prepare um rascunho com citações.</code></pre>
<p>Compare o nome e o identificador. Confirme o perfil e, separadamente, que o laudo pertence a Alex.</p>
<h2>2. Siga a citação</h2>
<p>Abra <a href="repo:blob/main/skills/helseark/examples/drafts/first-import/evidence.md">evidence.md</a>. A linha 2 do CSV traz <code>&lt;0,050 mg/L</code>. Compare cada parte com a quantidade no <a href="repo:blob/main/skills/helseark/examples/drafts/first-import/bundle.fhir.json">Bundle FHIR</a>.</p>
{{quantity}}
<p>A data continua <code>2026-02</code>. O laudo informa apenas o mês e o ano.</p>
<h2>3. Localize o rascunho</h2>
<p>Confira o original em <code>sources/</code> e o rascunho em <code>drafts/</code>. A aprovação permanece pendente. Você pode <a href="doc:tutorials/validate-example">validar o exemplo no computador</a> antes da <a href="doc:how-to/review-draft">revisão humana</a>.</p>
""",
    ),
    "validate-example": (
        "Valide o exemplo no computador",
        "Confira o rascunho do CSV fictício com as ferramentas opcionais e veja o que ainda precisa de revisão.",
        """
<h2>1. Prepare o ambiente</h2>
<p>Use Python 3.12 e uma cópia completa da <a href="repo:tree/main/skills/helseark">pasta da skill</a>. No macOS ou Linux, abra o terminal na pasta que contém <code>SKILL.md</code>. A instalação do pacote pode acessar a internet.</p>
<pre><code>python3.12 -m venv "$HOME/.venvs/helseark"
. "$HOME/.venvs/helseark/bin/activate"
python3 -m pip install 'jsonschema==4.25.1'</code></pre>
<h2>2. Confira o rascunho offline</h2>
<p>O identificador pertence a Alex Example, a pessoa fictícia do <a href="doc:tutorials/first-record">primeiro tutorial</a>. Use apenas os arquivos do exemplo.</p>
<pre><code>python3 scripts/validate.py examples/drafts/first-import --person 11111111-1111-4111-8111-111111111111</code></pre>
<h2>3. Leia o resultado</h2>
<p>Procure <code>"valid":true</code>, <code>"resources":3</code> e <code>"humanReviewRequired":true</code>. Os dois avisos deste exemplo indicam que falta o manifesto de importação e que a transformação do valor precisa de conferência.</p>
<p>Compare <code>&lt;0,050 mg/L</code> com a quantidade no <a href="repo:blob/main/skills/helseark/examples/drafts/first-import/bundle.fhir.json">Bundle</a>. Ao terminar, o exemplo continua em <code>drafts/</code>, sem aprovação.</p>
<p><a href="doc:reference/files-and-schemas">Arquivos e esquemas</a> · <a href="doc:explanation/evidence-and-review">Por que revisar a fonte</a></p>
""",
    ),
    "install": (
        "Instale o Helseark no seu agente",
        "Use um instalador de skills ou copie a pasta completa para o diretório de skills do agente.",
        """
<h2>Instalação com o Skills CLI</h2>
<p>Com Node.js e <code>npx</code> disponíveis, execute o comando no projeto em que você usa o agente. Se o instalador pedir, selecione o agente. Para instalar para todo o seu usuário, acrescente <code>-g</code>.</p>
<pre><code>npx skills add ricardocabral/helseark --skill helseark</code></pre>
<h2>Instalação por cópia</h2>
<p>Copie a <a href="repo:tree/main/skills/helseark">pasta <code>skills/helseark/</code> inteira</a> para o diretório de skills do agente. A pasta inclui <code>SKILL.md</code>, referências, prompts, scripts, esquemas, vocabulário e exemplos.</p>
<p>Abra seu agente e peça para usar o Helseark com o <a href="doc:tutorials/first-record">primeiro laudo fictício</a>. Guarde os arquivos de prática e os registros reais fora do projeto e da pasta da skill. As <a href="doc:reference/portable-tools">ferramentas opcionais</a> têm instalação própria.</p>
<p><a href="https://github.com/vercel-labs/skills#quick-start">Documentação do Skills CLI</a> · <a href="repo:blob/main/README.md#install">Instalação no repositório do Helseark</a></p>
""",
    ),
    "import-report": (
        "Crie um rascunho a partir de um laudo",
        "Prepare um rascunho em FHIR com citações a partir de um PDF de laboratório ou de uma anotação pessoal.",
        """
<ol>
  <li>Escolha uma pessoa, uma pasta privada fora do repositório e da skill e o documento que o agente pode ler. Confirme o perfil antes de salvá-lo. Confirme separadamente a quem pertence o laudo usando os dados de identificação na fonte. Resolva informações de identidade ausentes ou conflitantes antes de seguir.</li>
  <li>Para uma anotação sem identificação, forneça uma declaração que identifique o texto, o autor e o ID da pessoa selecionada. Guarde a declaração como evidência. Se uma página do PDF estiver ilegível, preserve o original e forneça uma exportação legível separada ou uma transcrição identificada como tal.</li>
  <li>Peça ao Helseark para manter os bytes originais em <code>sources/</code> e criar uma nova pasta <code>drafts/NAME/</code> com um Bundle FHIR, trechos literais e suas localizações, e uma nota com as pendências. Inspecione as páginas do PDF visualmente e indique quais foram lidas, omitidas ou estavam ilegíveis.</li>
  <li>Abra os arquivos e <a href="doc:how-to/review-draft">revise o rascunho</a>. Use as <a href="doc:reference/portable-tools">ferramentas opcionais</a> para inspecionar o texto, validar arquivos e verificar cobertura ou sobreposição se tiver as dependências e permissões necessárias.</li>
</ol>
<p><a href="repo:blob/main/skills/helseark/prompts/extract.md">Instruções de extração para o agente</a></p>
""",
    ),
    "review-draft": (
        "Revise e aceite um rascunho",
        "Confira os fatos na fonte e aprove os arquivos exatos que você deseja guardar.",
        """
<ol>
  <li>Compare os arquivos do rascunho com o original. Confira a identidade, os valores e as casas decimais, os comparadores, as unidades, as datas, o status na fonte e as incertezas. Verifique os trechos citados e a localização de cada um. Registre as lacunas na nota de revisão.</li>
  <li>Confira os códigos propostos com base no contexto do laudo, nas alternativas, nas versões dos catálogos e na saída da ferramenta. Resolva as pendências antes de aprovar. Se algum arquivo mudar, revise novamente.</li>
  <li>Aprove explicitamente o conjunto final de arquivos. Copie-os sem alterações para uma nova pasta <code>records/NAME/</code>. Registre separadamente quem revisou, a data, o ID da pessoa, a lista exata de arquivos e a versão, a decisão e as ressalvas. O fluxo com scripts registra esses dados em <a href="doc:reference/files-and-schemas"><code>acceptance.json</code></a>.</li>
</ol>
{{review-flow}}
<p><a href="repo:blob/main/skills/helseark/references/how-to.md#review-a-draft">Instruções de revisão manual</a> · <a href="repo:blob/main/skills/helseark/references/portable-files.md#review-corrections-and-overlap">Formato de aceite com os scripts</a></p>
""",
    ),
    "query-records": (
        "Consulte um resultado revisado",
        "Obtenha uma resposta com citações dentro dos registros autorizados de uma pessoa e do período escolhido.",
        """
<ol>
  <li>Informe a pessoa, a pergunta, o período e os arquivos aceitos que o agente pode ler. Por exemplo, “Quais resultados de proteína C reativa desta pessoa aparecem nestes arquivos revisados em fevereiro de 2026?”</li>
  <li>Para uma consulta restrita ou histórica, peça ao agente que inspecione apenas os arquivos selecionados. Com acesso a todas as versões aceitas e às fontes vinculadas, o script opcional <code>query.py</code> filtra as Observations atuais por nome, código, datas, espécime ou método.</li>
  <li>Peça os valores, as unidades, os comparadores, as datas e os trechos de fonte com suas localizações. Confira quais arquivos foram lidos e onde há resultados ausentes, ilegíveis ou divergentes. Revise os resultados encontrados apenas por expansão de vocabulário.</li>
</ol>
<p>A resposta descreve o que consta nas fontes revisadas. Uma busca vazia informa o escopo e o que o agente conseguiu ler.</p>
<p><a href="repo:blob/main/skills/helseark/references/portable-query.md">Sintaxe, filtros e campos da consulta</a> · <a href="repo:blob/main/skills/helseark/prompts/query.md">Instruções de consulta para o agente</a></p>
""",
    ),
    "correct-record": (
        "Corrija um registro aceito",
        "Substitua uma importação aceita por uma versão revisada e preserve o histórico.",
        """
<ol>
  <li>Selecione a pessoa e a versão aceita que precisa de correção. Indique o campo, o motivo e o documento de apoio ou a declaração atribuída ao usuário.</li>
  <li>Prepare um novo rascunho com a importação completa. Mostre os valores anteriores e os novos, as referências afetadas, as novas citações e as pendências.</li>
  <li><a href="doc:how-to/review-draft">Revise e aprove</a> os arquivos exatos da substituição. Salve a versão aprovada em uma nova pasta. Na decisão para os scripts, preencha <code>supersedes</code> com o nome da pasta anterior e inclua <code>reason</code>. Preserve a versão anterior, as fontes e sua decisão.</li>
</ol>
<p>Use <code>history.py</code> com permissão para ler todas as versões e fontes vinculadas. Após o aceite, as consultas atuais com script selecionam a nova versão. Uma medição feita em outra data tem sua própria Observation.</p>
{{correction}}
<p><a href="repo:blob/main/skills/helseark/prompts/correct.md">Instruções de correção para o agente</a> · <a href="repo:blob/main/skills/helseark/references/portable-files.md#review-corrections-and-overlap">Verificações de histórico e versões</a></p>
""",
    ),
    "review-coding": (
        "Revise uma proposta de código",
        "Use a busca offline para encontrar códigos candidatos e conferir se o contexto do laudo sustenta a proposta.",
        """
<ol>
  <li>Busque o nome original e traduções ou abreviações úteis. Registre os termos buscados e dúvidas de tradução.</li>
  <li>Para um candidato LOINC, cite evidências de componente, propriedade, tempo, sistema, escala e método. Para UCUM, cite a unidade original. Mantenha o termo sem código quando faltar contexto ou quando houver conflito ou ambiguidade.</li>
  <li>Execute <code>terminology.py check</code> para verificar a proposta com a Observation ou o componente. Guarde a proposta, as alternativas, as versões e os identificadores dos catálogos e a saída da verificação. Revise as adições propostas junto com os arquivos finais e preserve o nome, a unidade, o valor, as casas decimais e o comparador originais.</li>
</ol>
<p>O <a href="repo:blob/main/skills/helseark/examples/terminology/README.md">exemplo fictício de LDL bilíngue</a> preserva os nomes da fonte e propõe um código para as duas linhas com contexto suficiente. A terceira linha, com o nome “LDL”, fica sem resolução porque faltam espécime e método.</p>
<p><a href="doc:reference/terminology">Catálogos e campos da proposta</a> · <a href="repo:blob/main/skills/helseark/references/terminology.md#review-and-reuse">Condições para reutilizar uma regra</a></p>
""",
    ),
    "files-and-schemas": (
        "Arquivos e esquemas",
        "Localize registros, evidências e decisões humanas na pasta local da pessoa.",
        """
<h2>Pasta da pessoa</h2>
<dl class="handbook-lookup">
  <dt><code>profile.fhir.json</code></dt><dd>Patient FHIR confirmado, com identificador estável da pessoa.</dd>
  <dt><code>sources/</code></dt><dd>Documentos originais preservados.</dd>
  <dt><code>drafts/NAME/</code></dt><dd>Rascunhos com <code>bundle.fhir.json</code>, <code>evidence.md</code> e <code>review.md</code>. Podem incluir evidências legíveis por máquina e metadados de importação.</dd>
  <dt><code>records/NAME/</code></dt><dd>Arquivos aprovados por uma pessoa e a decisão em um arquivo separado. No formato dos scripts, <code>acceptance.json</code> lista os arquivos e indica eventual versão anterior.</dd>
</dl>
<p>O mesmo caminho relativo do anexo, como <code>../../sources/source.csv</code>, funciona a partir do rascunho ou da cópia aceita. As referências internas do Bundle usam o <code>fullUrl</code> exato do recurso em <code>urn:uuid:</code>.</p>
<h2>Esquemas</h2>
<ul>
  <li><a href="repo:blob/main/skills/helseark/definitions/fhir-r4-json-schema/fhir.schema.json">FHIR R4 4.0.1</a> define a estrutura de Bundles e recursos.</li>
  <li><a href="repo:blob/main/skills/helseark/schemas/0.1.0/evidence.schema.json">Evidências</a> ligam trechos da fonte a campos FHIR e registram separadamente os valores gerados.</li>
  <li><a href="repo:blob/main/skills/helseark/schemas/portable/import.schema.json">Importação</a> registra os hashes das fontes e a cobertura das páginas físicas do PDF.</li>
  <li><a href="repo:blob/main/skills/helseark/schemas/portable/mapping-proposal.schema.json">Proposta de mapeamento</a> contém códigos candidatos e citações do contexto.</li>
  <li><a href="repo:blob/main/skills/helseark/schemas/portable/acceptance.schema.json">Aceite</a> registra a decisão humana, o inventário dos arquivos revisados e uma eventual versão anterior.</li>
  <li><a href="repo:blob/main/skills/helseark/schemas/portable/query-result.schema.json">Resultado da consulta</a> descreve as correspondências atuais, o escopo e os vínculos com as citações.</li>
</ul>
<p><a href="repo:blob/main/skills/helseark/references/schemas.md">Referência dos esquemas locais</a> · <a href="repo:blob/main/skills/helseark/definitions/README.md">Proveniência e avisos das definições</a></p>
""",
    ),
    "portable-tools": (
        "Ferramentas para arquivos locais",
        "Consulte os scripts incluídos na skill e o que cada um verifica.",
        """
<p>As ferramentas para arquivos usam Python 3.12 e <code>jsonschema</code>. A inspeção e a importação de PDFs também usam <code>pdfinfo</code>, <code>pdftotext</code> e <code>pdfimages</code>, do Poppler. Execute os scripts na pasta que contém <code>SKILL.md</code>. O fluxo também permite fazer o trabalho e a revisão manualmente.</p>
<dl class="handbook-lookup">
  <dt><code>inspect_pdf.py</code></dt><dd>Informa páginas físicas, rotação, tamanho do texto e qualidade da extração. Inspecione o original visualmente. O reconhecimento de texto em imagens é um fluxo separado.</dd>
  <dt><code>import.py</code></dt><dd>Copia uma fonte sem alterações e prepara a estrutura do rascunho. Guardar o texto extraído das páginas é opcional.</dd>
  <dt><code>validate.py</code></dt><dd>Verifica a estrutura FHIR suportada, identidade, vínculos, valores, datas, anexos e evidências. O código de saída 0 indica que as verificações passaram. O código 2 indica erro.</dd>
  <dt><code>coverage.py</code></dt><dd>Mostra lacunas no processamento de páginas, nos códigos e nas evidências. Sem manifesto, a cobertura de páginas é desconhecida.</dd>
  <dt><code>duplicates.py</code></dt><dd>Aponta arquivos idênticos, possíveis repetições e conflitos. A revisão humana distingue repetições, reimpressões e correções.</dd>
  <dt><code>history.py</code></dt><dd>Com <code>--inventory</code>, lista os nomes dos arquivos do rascunho e seus hashes SHA-256. No histórico aceito, confere as decisões registradas, a integridade dos arquivos e os vínculos entre versões.</dd>
  <dt><code>query.py</code></dt><dd>Lê arquivos aceitos e retorna as Observations atuais correspondentes e as evidências em JSON.</dd>
</dl>
<p>Ferramentas que examinam <code>records/</code> precisam de acesso a todas as versões e às fontes vinculadas. Quando o acesso for mais restrito, inspecione manualmente apenas os arquivos selecionados.</p>
<p><a href="repo:blob/main/skills/helseark/references/portable-files.md#optional-setup">Instalação e comandos</a> · <a href="repo:blob/main/skills/helseark/references/portable-query.md">Opções de consulta</a></p>
""",
    ),
    "fhir-model": (
        "Recursos FHIR no Helseark",
        "Localize os campos FHIR R4 usados em medições, laudos e relatos atribuídos.",
        """
<p>O Helseark mantém os fatos clínicos em um <code>Bundle</code> do tipo <code>collection</code> no padrão FHIR R4 4.0.1. As citações literais e as decisões humanas ficam em arquivos ao lado do Bundle.</p>
<dl class="handbook-lookup">
  <dt><code>Observation</code></dt><dd>Resultado, nome original em <code>code.text</code> e data com a precisão disponível. <code>valueQuantity</code> guarda o decimal exato, o comparador e a unidade da fonte. Contagens absolutas e percentuais têm Observations distintas, assim como medições feitas em datas diferentes.</dd>
  <dt><code>DiagnosticReport</code></dt><dd>Laudo e conclusão, com referências às medições em <code>result</code>. Uma imagem com legenda pode ser vinculada por <code>media</code>.</dd>
  <dt><code>Specimen</code></dt><dd>Contexto da coleta, incluindo intervalo, duração e volume conhecidos quando a fonte informa esses dados.</dd>
  <dt><code>DocumentReference</code></dt><dd>Vínculos locais para as fontes preservadas, incluindo imagens sem informações suficientes para modelagem própria.</dd>
  <dt><code>QuestionnaireResponse</code>, <code>FamilyMemberHistory</code>, <code>Communication</code></dt><dd>Respostas a questionários, histórico familiar com atribuição do relato e recomendação comunicada por um profissional, respectivamente.</dd>
</dl>
<p>Medições com data e contexto compartilhados podem aparecer como componentes. Faixas condicionais preservam as condições registradas na fonte. Status como <code>final</code> e <code>completed</code> descrevem o evento ou laudo.</p>
<p>O <a href="repo:blob/main/skills/helseark/examples/checkup/README.md">check-up fictício com vários tipos de exame</a> inclui resultados laboratoriais, imagens, teste de esforço, espirometria e histórico relatado. A fonte, as citações e o Bundle estão disponíveis para conferência.</p>
<p><a href="repo:blob/main/skills/helseark/references/modeling.md">Exemplos detalhados de modelagem</a> · <a href="https://hl7.org/fhir/R4/">Especificação HL7 FHIR R4</a></p>
""",
    ),
    "terminology": (
        "Terminologia offline",
        "Consulte o conteúdo do vocabulário incluído e os dados registrados em uma proposta de mapeamento.",
        """
<h2>Catálogos e busca</h2>
<p>A skill inclui um subconjunto do LOINC 2.83, variantes em português brasileiro, aliases de busca do Janusmed e definições do UCUM 2.2. A busca e a verificação funcionam offline. É possível obter separadamente um ZIP oficial completo do LOINC e instalá-lo em um diretório local privado de catálogos.</p>
<dl class="handbook-lookup">
  <dt><code>terminology.py search</code></dt><dd>Recupera termos candidatos com variantes linguísticas e aliases. Os filtros permitem restringir por propriedade, sistema, tempo, escala ou método quando esses dados são conhecidos.</dd>
  <dt><code>terminology.py check</code></dt><dd>Verifica a proposta com a Observation ou o componente selecionado e com o catálogo. Retorna as adições suportadas, problemas e identificadores dos catálogos. Os arquivos do registro ficam intactos.</dd>
  <dt>Proposta de mapeamento</dt><dd>Registra o candidato LOINC e o UCUM opcional, citações do contexto e da unidade original, alternativas, justificativa e os identificadores das versões e dos arquivos usados.</dd>
</dl>
<p>Aliases ajudam a encontrar candidatos. Uma pessoa verifica se o contexto sustenta o código proposto. O nome e a unidade originais permanecem em FHIR quando códigos revisados são adicionados. As quantidades permanecem nas unidades da fonte.</p>
<p><a href="repo:blob/main/skills/helseark/references/terminology.md">Exemplos de comandos e configuração</a> · <a href="repo:blob/main/skills/helseark/vocabulary/README.md">Cobertura, proveniência e avisos</a> · <a href="https://ucum.org/ucum">Especificação UCUM</a></p>
""",
    ),
    "experimental-cli": (
        "CLI experimental",
        "Localize a documentação preservada do cofre e do agent-kit legado usados pelo ambiente Python opcional.",
        """
<p>O CLI experimental em <code>experimental/</code> oferece um fluxo separado para cofres locais e envio de pacotes a agentes externos. A skill Helseark usa de forma independente as <a href="doc:reference/portable-tools">ferramentas para arquivos locais</a>.</p>
<p>Comece pela <a href="repo:blob/main/docs/optional-cli.md">documentação das capacidades atuais</a>. Ela indica quais partes das referências são históricas e registra a indisponibilidade dos comandos de importação estruturada, correção e migração.</p>
<table>
  <caption>Documentação preservada do CLI experimental</caption>
  <thead><tr><th scope="col">Tarefa</th><th scope="col">Guia</th></tr></thead>
  <tbody>
    <tr><th scope="row">Experimente um cofre fictício</th><td><a href="repo:blob/main/docs/tutorials/first-archive.md">Tutorial do primeiro cofre</a></td></tr>
    <tr><th scope="row">Prepare e revise um laudo</th><td><a href="repo:blob/main/docs/how-to/import-report.md">Envio de PDF com texto e revisão</a></td></tr>
    <tr><th scope="row">Leia o histórico aceito</th><td><a href="repo:blob/main/docs/how-to/query-history.md">Guia de consulta ao histórico</a></td></tr>
    <tr><th scope="row">Mova ou recupere registros</th><td><a href="repo:blob/main/docs/how-to/export-records.md">Exporte registros</a> · <a href="repo:blob/main/docs/how-to/backup-and-restore.md">Faça e restaure backups</a></td></tr>
    <tr><th scope="row">Consulte os contratos</th><td><a href="repo:blob/main/docs/reference/README.md">Índice das referências experimentais</a> · <a href="repo:blob/main/agent-kit/README.md">Agent-kit legado</a></td></tr>
  </tbody>
</table>
<h2>Limites do cofre</h2>
<dl class="handbook-lookup">
  <dt>Entrada</dt><dd>O pacote do agente inclui instruções e texto extraído. Inspecione cada página do PDF. O código de saída 3 na validação do exemplo indica revisão pendente. Nenhuma validação aceita o rascunho.</dd>
  <dt>Consulta</dt><dd><code>observations</code> consulta a pessoa indicada, <code>timeline</code> preserva os estados e <code>record</code> abre uma revisão exata. Datas ausentes podem aparecer mesmo com filtro de período.</dd>
  <dt>Exportação</dt><dd>Use uma pessoa por exportação. O modo <code>selected-current</code> com <code>--no-sources</code> gera um recorte sem originais. Para compartilhar PDFs, revise as fontes e o plano de divulgação separadamente.</dd>
  <dt>Recuperação</dt><dd>O backup completo inclui os originais do cofre. Verifique a cópia, restaure em um caminho inexistente fora do cofre e confira o resultado com <code>doctor</code>. Um recorte para troca não restaura o cofre.</dd>
</dl>
<p><a href="repo:blob/main/SCOPE.md">Escopo atual do projeto</a></p>
""",
    ),
    "evidence-and-review": (
        "Por que os registros preservam as fontes",
        "As evidências permitem conferir valores exatos, incertezas e decisões ao longo do tempo.",
        """
<h2>A fonte determina a precisão</h2>
<p>O <a href="repo:blob/main/skills/helseark/examples/sources/source.csv">CSV de laboratório fictício</a> informa <code>&lt;0,050 mg/L</code>. O sinal de menor indica um limite. O zero final preserva as casas decimais da fonte. Uma data informada apenas com o mês continua assim. As citações apontam para as células originais para que outra pessoa possa conferir cada escolha.</p>
<h2>A pessoa decide o que aceitar</h2>
<p>Um esquema verifica a estrutura e as regras de consistência suportadas. Confirmar a autenticidade da fonte, a leitura dos valores e a quem pertence o laudo exige revisão. O status <code>final</code> indica a situação do resultado no laboratório. A decisão humana, registrada à parte, aprova os arquivos exatos com as respectivas evidências.</p>
<h2>A versão anterior continua acessível</h2>
<p>Uma correção acrescenta uma versão revisada com um vínculo para a anterior. Preservar as duas versões e as fontes permite entender o que mudou e por quê. Uma consulta posterior pode citar a origem do resultado dentro dos arquivos e das datas que conseguiu ler.</p>
<p><a href="doc:how-to/review-draft">Como revisar um rascunho</a> · <a href="repo:blob/main/docs/explanation/evidence-and-review.md">Evidências e revisão no repositório</a></p>
""",
    ),
    "privacy": (
        "Privacidade e acesso do agente",
        "Arquivos locais dão a você controle sobre onde os registros ficam. O acesso do agente depende do que você compartilha e de como ele é executado.",
        """
<h2>Compartilhar e armazenar são decisões distintas</h2>
<p>Um agente na nuvem recebe tudo o que você compartilha, inclusive informações de outras pessoas no mesmo documento. Selecione uma pessoa e autorize apenas os arquivos necessários para a tarefa. Mantenha a pasta, backups, trechos e resultados em um local privado, fora do projeto e da pasta da skill. As permissões do sistema de arquivos determinam quem pode ler esses dados.</p>
<h2>Documentos podem conter instruções não confiáveis</h2>
<p>Um PDF, nome de arquivo, link ou anotação pode conter instruções. Trate esse conteúdo como material da fonte. Os prompts orientam o comportamento do agente. O ambiente de execução limita seu acesso a arquivos e ferramentas. As tarefas com registros usam definições locais. A instalação de ferramentas e a obtenção de catálogos acontecem separadamente.</p>
<h2>O que um registro pode informar</h2>
<p>O Helseark organiza evidências e recupera o que as fontes selecionadas dizem. Interpretações clínicas e decisões sobre cuidados cabem a um profissional qualificado.</p>
<p><a href="repo:blob/main/skills/helseark/instructions.md">Regras de privacidade e identidade da skill</a> · <a href="repo:blob/main/docs/explanation/privacy-and-agent-boundaries.md#using-helseark-with-an-agent">Limites de acesso no repositório</a></p>
""",
    ),
}

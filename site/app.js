/* Painel "Para onde vai o dinheiro dos brasileiros". Sem dependências externas. */
(function () {
  'use strict';
  const D = { bcb: null, mercado: null, indices: null, tesouro: null, fundos: null, manual: null, meta: null };
  const $ = (s, el) => (el || document).querySelector(s);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
  const rotMes = (m) => (m ? MESES[+m.slice(5, 7) - 1] + '/' + m.slice(2, 4) : '');
  const nf = (v, d) => v.toLocaleString('pt-BR', { minimumFractionDigits: d, maximumFractionDigits: d });
  function grandeza(v, moeda) { // v em milhões
    if (v == null || isNaN(v)) return '—';
    const a = Math.abs(v), s = v < 0 ? '−' : '';
    if (a >= 1e6) return s + moeda + ' ' + nf(a / 1e6, 2) + ' tri';
    if (a >= 1e3) return s + moeda + ' ' + nf(a / 1e3, 1) + ' bi';
    return s + moeda + ' ' + nf(a, 0) + ' mi';
  }
  const reais = (v) => grandeza(v, 'R$');
  const dolares = (v) => grandeza(v, 'US$');
  const pct = (v) => (v == null ? '—' : nf(v, 2).replace('-', '−') + '%');
  const inteiro = (v) => (v == null ? '—' : nf(v, 0));

  /* ---------- acesso aos dados ---------- */
  const serie = (id) => (D.bcb && D.bcb.series && D.bcb.series[id]) || null;
  const pontos = (id) => (serie(id) ? serie(id).pontos : []);
  const ultimo = (p) => (p && p.length ? p[p.length - 1] : null);
  const soma12 = (p) => (p.length >= 12 ? p.slice(-12).reduce((a, x) => a + x[1], 0) : null);
  const valorEm = (p, mes) => { const x = p.find((q) => q[0] === mes); return x ? x[1] : null; };
  const SEM_CLASSE = 'Outros e não classificados';
  const fundosMes = (mes) => ((D.fundos && D.fundos.mensal) || []).filter((r) => r.mes === mes);
  const mesesFundos = () => Array.from(new Set(((D.fundos && D.fundos.mensal) || []).map((r) => r.mes))).sort();
  const tesouroMensal = () => (D.tesouro && D.tesouro.mensal) || [];
  function ipca12() {
    const p = pontos('ipca_mes'), out = [];
    for (let i = 11; i < p.length; i++) {
      let f = 1; for (let j = i - 11; j <= i; j++) f *= 1 + p[j][1] / 100;
      out.push([p[i][0], (f - 1) * 100]);
    }
    return out;
  }

  /* ---------- peças de tela ---------- */
  const cartao = (rot, val, sub) => '<div class="cartao"><div class="rot">' + esc(rot) + '</div><div class="val">' + esc(val) + '</div>' + (sub ? '<div class="sub">' + esc(sub) + '</div>' : '') + '</div>';
  const vazio = (msg) => '<div class="vazio">' + msg + '</div>';
  const painel = (titulo, desc, corpo) => '<section class="painel"><h3>' + titulo + '</h3>' + (desc ? '<p class="desc">' + desc + '</p>' : '') + corpo + '</section>';
  function tabela(cab, linhas, classe) {
    return '<div class="rolagem"><table' + (classe ? ' class="' + classe + '"' : '') + '><thead><tr>' + cab.map((c) => '<th>' + esc(c) + '</th>').join('') + '</tr></thead><tbody>' +
      linhas.map((l) => '<tr>' + l.map((c) => (c && c.html ? c.html : '<td>' + esc(c) + '</td>')).join('') + '</tr>').join('') + '</tbody></table></div>';
  }
  const verTabela = (cab, linhas) => '<details class="tabela"><summary>Ver tabela</summary>' + tabela(cab, linhas) + '</details>';

  function eixo(min, max) { // marcas "redondas" entre min e max
    if (min === max) { max = min + 1; }
    const bruto = (max - min) / 4, pot = Math.pow(10, Math.floor(Math.log10(bruto)));
    const passo = [1, 2, 2.5, 5, 10].map((k) => k * pot).find((k) => k >= bruto);
    const ini = Math.floor(min / passo) * passo, marcas = [];
    for (let v = ini; v <= max + passo * 0.999; v += passo) marcas.push(+v.toFixed(10));
    return marcas;
  }
  const W = 720, H = 250, ML = 70, MR = 10, MT = 10, MB = 26;

  function barras(p, fmt, opt) { // p: [[mes, valor]]
    opt = opt || {};
    p = p.filter((x) => x[1] != null).slice(-(opt.n || 24));
    if (!p.length) return vazio('Sem dados para este gráfico ainda.');
    const vs = p.map((x) => x[1]);
    const marcas = eixo(Math.min(0, Math.min.apply(null, vs)), Math.max(0, Math.max.apply(null, vs)));
    const lo = marcas[0], hi = marcas[marcas.length - 1];
    const y = (v) => MT + (hi - v) / (hi - lo) * (H - MT - MB), passo = (W - ML - MR) / p.length;
    const lb = Math.max(3, Math.min(18, passo - 2)), cada = Math.ceil(p.length / 8), y0 = y(0);
    let s = '<svg class="graf" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(opt.rotulo || 'Gráfico de barras por mês') + '">';
    marcas.forEach((m) => { s += '<line x1="' + ML + '" x2="' + (W - MR) + '" y1="' + y(m) + '" y2="' + y(m) + '" stroke="var(--grade)"/><text x="' + (ML - 8) + '" y="' + (y(m) + 4) + '" text-anchor="end">' + esc(fmt(m)) + '</text>'; });
    p.forEach((x, i) => {
      const cx = ML + passo * (i + 0.5), x1 = cx - lb / 2, yv = y(x[1]), h = Math.abs(yv - y0), r = Math.min(4, lb / 2, h);
      const d = x[1] >= 0
        ? 'M' + x1 + ' ' + y0 + 'V' + (yv + r) + 'Q' + x1 + ' ' + yv + ' ' + (x1 + r) + ' ' + yv + 'H' + (x1 + lb - r) + 'Q' + (x1 + lb) + ' ' + yv + ' ' + (x1 + lb) + ' ' + (yv + r) + 'V' + y0 + 'Z'
        : 'M' + x1 + ' ' + y0 + 'V' + (yv - r) + 'Q' + x1 + ' ' + yv + ' ' + (x1 + r) + ' ' + yv + 'H' + (x1 + lb - r) + 'Q' + (x1 + lb) + ' ' + yv + ' ' + (x1 + lb) + ' ' + (yv - r) + 'V' + y0 + 'Z';
      s += '<path d="' + d + '" fill="var(' + (opt.cor || (x[1] >= 0 ? '--pos' : '--neg')) + ')"/>';
      if (i % cada === (p.length - 1) % cada) s += '<text x="' + cx + '" y="' + (H - 8) + '" text-anchor="middle">' + rotMes(x[0]) + '</text>';
      s += '<rect class="alvo" x="' + (cx - passo / 2) + '" y="' + MT + '" width="' + passo + '" height="' + (H - MT - MB) + '" data-dica="' + esc(rotMes(x[0]) + ': ' + fmt(x[1])) + '"/>';
    });
    s += '<line x1="' + ML + '" x2="' + (W - MR) + '" y1="' + y0 + '" y2="' + y0 + '" stroke="var(--text-secondary)"/></svg>';
    return s + verTabela(['Mês', opt.coluna || 'Valor'], p.slice().reverse().map((x) => [rotMes(x[0]), fmt(x[1])]));
  }

  function linhas(series, fmt, opt) { // series: [{nome, cor, p:[[mes,valor]]}]
    opt = opt || {};
    series = series.filter((s) => s.p && s.p.length);
    if (!series.length) return vazio('Sem dados para este gráfico ainda.');
    const meses = Array.from(new Set([].concat.apply([], series.map((s) => s.p.map((x) => x[0]))))).sort().slice(-(opt.n || 60));
    const mapas = series.map((s) => new Map(s.p)), vs = [];
    meses.forEach((m) => mapas.forEach((mp) => { if (mp.has(m)) vs.push(mp.get(m)); }));
    const marcas = eixo(opt.zero ? Math.min(0, Math.min.apply(null, vs)) : Math.min.apply(null, vs), Math.max.apply(null, vs));
    const lo = marcas[0], hi = marcas[marcas.length - 1];
    const x = (i) => ML + (meses.length > 1 ? i / (meses.length - 1) : 0.5) * (W - ML - MR), y = (v) => MT + (hi - v) / (hi - lo) * (H - MT - MB);
    const cada = Math.ceil(meses.length / 8), larg = (W - ML - MR) / Math.max(1, meses.length - 1);
    let s = series.length > 1 ? '<div class="legenda">' + series.map((q) => '<span style="--c:var(' + q.cor + ')">' + esc(q.nome) + '</span>').join('') + '</div>' : '';
    s += '<svg class="graf" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(opt.rotulo || 'Gráfico de linhas por mês') + '">';
    marcas.forEach((m) => { s += '<line x1="' + ML + '" x2="' + (W - MR) + '" y1="' + y(m) + '" y2="' + y(m) + '" stroke="var(--grade)"/><text x="' + (ML - 8) + '" y="' + (y(m) + 4) + '" text-anchor="end">' + esc(fmt(m)) + '</text>'; });
    series.forEach((q, k) => {
      let d = '', pen = false;
      meses.forEach((m, i) => { if (mapas[k].has(m)) { d += (pen ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(mapas[k].get(m)).toFixed(1); pen = true; } else pen = false; });
      s += '<path d="' + d + '" fill="none" stroke="var(' + q.cor + ')" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>';
    });
    meses.forEach((m, i) => {
      if (i % cada === (meses.length - 1) % cada) s += '<text x="' + x(i) + '" y="' + (H - 8) + '" text-anchor="' + (i === meses.length - 1 ? 'end' : 'middle') + '">' + rotMes(m) + '</text>';
      const dica = rotMes(m) + '\n' + series.map((q, k) => (series.length > 1 ? q.nome + ': ' : '') + (mapas[k].has(m) ? fmt(mapas[k].get(m)) : '—')).join('\n');
      s += '<rect class="alvo" x="' + (x(i) - larg / 2) + '" y="' + MT + '" width="' + larg + '" height="' + (H - MT - MB) + '" data-dica="' + esc(dica) + '"/>';
    });
    s += '</svg>';
    return s + verTabela(['Mês'].concat(series.map((q) => q.nome)), meses.slice().reverse().map((m) => [rotMes(m)].concat(mapas.map((mp) => (mp.has(m) ? fmt(mp.get(m)) : '—')))));
  }

  function barrasH(itens, fmt) { // itens: [{nome, valor, nota}]
    itens = itens.filter((i) => i.valor != null);
    if (!itens.length) return vazio('Sem dados para este mês.');
    const max = Math.max.apply(null, itens.map((i) => Math.abs(i.valor))) || 1, temNeg = itens.some((i) => i.valor < 0);
    let s = '<div class="hbar">';
    itens.forEach((i) => {
      const w = Math.abs(i.valor) / max * (temNeg ? 50 : 100);
      const estilo = temNeg ? (i.valor < 0 ? 'right:50%;width:' + w + '%' : 'left:50%;width:' + w + '%') : 'left:0;width:' + w + '%';
      s += '<div class="nome" title="' + esc(i.nome) + '">' + esc(i.nome) + (i.nota ? ' <span class="selo">' + esc(i.nota) + '</span>' : '') + '</div>' +
        '<div class="trilho" data-dica="' + esc(i.nome + ': ' + fmt(i.valor)) + '">' + (temNeg ? '<b style="left:50%"></b>' : '') + '<i class="' + (i.valor < 0 ? 'negativo' : '') + '" style="' + estilo + '"></i></div>' +
        '<div class="valor">' + esc(fmt(i.valor)) + '</div>';
    });
    return s + '</div>';
  }

  /* ---------- abas ---------- */
  const ABAS = {};

  /* ---------- painel macro: quadros de indicadores, sem gráficos ---------- */
  const diaMes = (iso) => (iso ? iso.slice(8, 10) + '/' + MESES[+iso.slice(5, 7) - 1] : '');
  function seta(v, unid) {
    if (v == null || isNaN(v)) return '<span class="var" aria-label="sem dado">—</span>';
    const dir = Math.abs(v) < 0.005 ? 'estavel' : v > 0 ? 'alta' : 'queda';
    const txt = nf(Math.abs(v), 2) + unid;
    const forma = dir === 'alta' ? '<path d="M6 1.5 11 10.5H1Z"/>' : dir === 'queda' ? '<path d="M6 10.5 1 1.5h10Z"/>' : '<circle cx="6" cy="6" r="3"/>';
    const fala = dir === 'estavel' ? 'estável' : dir + ' de ' + txt;
    return '<span class="var ' + dir + '" aria-label="' + fala + '"><svg viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">' + forma + '</svg><span aria-hidden="true">' + (dir === 'queda' ? '−' : dir === 'alta' ? '+' : '') + txt + '</span></span>';
  }
  function quadro(titulo, desc, periodos, itens, unid) { // itens: [{nome, detalhe, valor, vars:[...]}]
    const n = periodos.length;
    let h = '<section class="painel quadro" style="--n:' + n + '"><h3>' + esc(titulo) + '</h3><p class="desc">' + esc(desc) + '</p><div role="table" aria-label="' + esc(titulo) + '">';
    h += '<div class="ind cab" role="row"><div class="ind-topo"><div role="columnheader">Indicador</div><div class="ind-valor" role="columnheader">Valor</div></div><div class="ind-vars">' + periodos.map((x) => '<div class="ind-var" role="columnheader">' + x + '</div>').join('') + '</div></div>';
    itens.forEach((it) => {
      h += '<div class="ind' + (it.semDado ? ' sem-dado' : '') + '" role="row"><div class="ind-topo"><div class="ind-nome" role="rowheader"><strong>' + esc(it.nome) + '</strong><span>' + esc(it.detalhe || '') + (it.link ? ' · <a href="' + esc(it.link) + '" target="_blank" rel="noopener">consultar na fonte oficial</a>' : '') + '</span></div><div class="ind-valor" role="cell">' + esc(it.valor) + '</div></div>' +
        '<div class="ind-vars">' + it.vars.map((v, k) => '<div class="ind-var" role="cell" data-rot="' + periodos[k] + '">' + seta(v, unid) + '</div>').join('') + '</div></div>';
    });
    return h + '</div></section>';
  }
  function variaMensal(p) { // p: [[mes, valor]] -> último valor e variação contra 1 e 12 meses antes
    const u = ultimo(p); if (!u) return null;
    const antes = (k) => { const i = p.length - 1 - k; return i >= 0 ? p[i][1] : null; };
    return { mes: u[0], valor: u[1], m1: antes(1), m12: antes(12) };
  }
  const pc = (a, b) => (a == null || !b ? null : (a / b - 1) * 100);
  const pp = (a, b) => (a == null || b == null ? null : a - b);

  // Índices de ações, do maior movimento do dia (para cima ou para baixo) ao menor
  const indicesAcoes = () => ((D.indices && D.indices.indices) || []).slice().sort((a, b) => Math.abs((b.dia && b.dia.var) || 0) - Math.abs((a.dia && a.dia.var) || 0));
  const linhaIndice = (i, n) => ({
    nome: i.nome, detalhe: i.pais + ' · ' + diaMes(i.data), valor: nf(i.valor, i.valor < 1000 ? 2 : 0),
    vars: [i.dia && i.dia.var, i.mes && i.mes.var, i.ano && i.ano.var, i.ytd && i.ytd.var].slice(0, n),
  });
  ABAS.indices = function () {
    const todos = (D.indices && D.indices.indices) || [], com = indicesAcoes().filter((i) => i.data), sem = todos.filter((i) => !i.data);
    let h = '<h2>Índices de ações</h2><p class="lead">Principal índice de ações de cada uma das 50 maiores economias, ordenado pelo tamanho da variação do dia, seja alta ou queda.</p>';
    if (!todos.length) return h + vazio('Aguardando a primeira coleta dos índices.');
    h += '<div class="grade">' + cartao('Índices com dados', com.length + ' de ' + todos.length, 'atualizados automaticamente') + (com.length ? cartao('Maior variação do dia', com[0].nome, (com[0].dia.var > 0 ? '+' : '−') + nf(Math.abs(com[0].dia.var), 2) + '% · ' + com[0].pais) : '') + '</div>';
    if (com.length) h += quadro('Ranking por variação do dia', 'Variações em moeda local. "No ano" compara com o último fechamento do ano anterior.', ['1 dia', '1 mês', '12 meses', 'No ano'], com.map((i) => linhaIndice(i, 4)), '%');
    if (sem.length) h += painel('Aguardando fonte de dados (' + sem.length + ')', 'Índices já mapeados, à espera de um fornecedor que permita coleta automática.', '<p class="nota" style="max-width:none">' + sem.map((i) => esc(i.pais + ' (' + i.nome + ')')).join(' · ') + '</p>');
    h += '<p class="nota">Cada bolsa fecha em horário e calendário próprios; a data ao lado do país indica o fechamento usado. A lista de economias segue o tamanho do PIB e ainda precisa ser conferida com o ranking do FMI.</p>';
    return h;
  };

  ABAS.macro = function () {
    let h = '<h2>Painel macro</h2><p class="lead">Os grandes números em uma tela. As setas mostram a direção e o tamanho da variação em cada período.</p>';
    // 1. Bolsas: três fixas e as cinco maiores variações do dia
    const comDado = indicesAcoes().filter((i) => i.data), fixas = ['Ibovespa', 'S&P 500', 'Nasdaq Composite'];
    const bolsas = fixas.map((n) => comDado.find((i) => i.nome === n) || { nome: n, falta: true });
    const destaques = comDado.filter((i) => fixas.indexOf(i.nome) < 0).slice(0, 5);
    if (bolsas.length || destaques.length) {
      h += quadro('Bolsas', 'Ibovespa, S&P 500 e Nasdaq, seguidos das maiores variações do dia entre os demais índices (' + destaques.length + ' de ' + comDado.filter((i) => fixas.indexOf(i.nome) < 0).length + ' com dados).', ['1 dia', '1 mês', '12 meses'], bolsas.concat(destaques).map((i) => (i.falta ? { nome: i.nome, detalhe: 'sem fonte automática ainda', valor: '—', vars: [null, null, null], semDado: true } : linhaIndice(i, 3))), '%');
    }
    // 1b. Câmbio, petróleo e volatilidade (diário)
    const mer = ((D.mercado && D.mercado.indicadores) || []).map((i) => ({
      nome: i.nome,
      detalhe: i.data ? (i.detalhe ? i.detalhe + ' · ' : '') + diaMes(i.data) : (i.detalhe ? i.detalhe + ' · ' : '') + 'sem fonte automática ainda',
      valor: i.data ? (i.prefixo || '') + nf(i.valor, i.casas == null ? 2 : i.casas) : '—',
      vars: [i.dia && i.dia.var, i.mes && i.mes.var, i.ano && i.ano.var], semDado: !i.data, link: !i.data && /^https:\/\//.test(i.link || '') ? i.link : null,
    }));
    h += mer.length ? quadro('Câmbio, petróleo e volatilidade', 'Fechamento mais recente de cada fonte; a data aparece ao lado do nome.', ['1 dia', '1 mês', '12 meses'], mer, '%') : painel('Câmbio, petróleo e volatilidade', '', vazio('Aguardando a primeira coleta.'));
    // 2. Juros e inflação (mensal, em pontos percentuais)
    const juros = [];
    const se = variaMensal(pontos('selic_meta')), ip = variaMensal(ipca12());
    if (se) juros.push({ nome: 'Selic', detalhe: 'meta, ao ano · ' + rotMes(se.mes), valor: pct(se.valor), vars: [pp(se.valor, se.m1), pp(se.valor, se.m12)] });
    if (ip) juros.push({ nome: 'IPCA', detalhe: 'acumulado em 12 meses · ' + rotMes(ip.mes), valor: pct(ip.valor), vars: [pp(ip.valor, ip.m1), pp(ip.valor, ip.m12)] });
    if (juros.length) h += quadro('Juros e inflação', 'Variação em pontos percentuais (p.p.).', ['1 mês', '12 meses'], juros, ' p.p.');
    // 3. Onde está o dinheiro (saldos mensais)
    const din = [], todas = ((D.fundos && D.fundos.mensal) || []).filter((r) => r.classe !== SEM_CLASSE);
    const fu = variaMensal(mesesFundos().map((m) => [m, todas.filter((r) => r.mes === m).reduce((a, r) => a + r.pl_sem_cotas, 0)]));
    const po = variaMensal(pontos('poupanca_saldo')), te = variaMensal((D.tesouro && D.tesouro.estoque) || []);
    const linha = (nome, det, x) => { if (x) din.push({ nome: nome, detalhe: det + ' · ' + rotMes(x.mes), valor: reais(x.valor), vars: [pc(x.valor, x.m1), pc(x.valor, x.m12)] }); };
    linha('Fundos de investimento', 'patrimônio, sem fundos de cotas', fu);
    linha('Poupança', 'saldo', po);
    linha('Tesouro Direto', 'estoque', te);
    const banc = (D.manual && D.manual.bancarios) || [];
    Array.from(new Set(banc.map((r) => r.instrumento))).forEach((n) => linha(n, 'estoque', variaMensal(banc.filter((r) => r.instrumento === n && r.estoque != null).map((r) => [r.mes, r.estoque]))));
    linha('Ações', 'valor de mercado', variaMensal(((D.manual && D.manual.acoes) || []).filter((r) => r.valor_mercado != null).map((r) => [r.mes, r.valor_mercado])));
    h += din.length ? quadro('Onde está o dinheiro', 'Saldo mais recente de cada classe de ativo. O saldo muda por entrada de dinheiro e também por rendimento.', ['1 mês', '12 meses'], din, '%') : painel('Onde está o dinheiro', '', vazio('Aguardando a primeira coleta.'));
    h += '<p class="nota">As setas indicam direção, não se a variação é boa ou ruim. Os saldos não devem ser somados: fundos aplicam em títulos públicos e bancários. Entradas e saídas de cada ativo estão nas abas seguintes; CDB, LCI, LCA e ações entram quando as planilhas manuais forem preenchidas.</p>';
    return h;
  };

  ABAS.poupanca = function () {
    const saldo = pontos('poupanca_saldo'), cap = pontos('poupanca_captacao'), us = ultimo(saldo), uc = ultimo(cap), c12 = soma12(cap);
    let h = '<h2>Poupança</h2><p class="lead">Saldo e captação líquida (depósitos menos retiradas) da caderneta, SBPE e rural somados. Fonte: Banco Central.</p><div class="grade">';
    h += cartao('Saldo', us ? reais(us[1]) : '—', us ? rotMes(us[0]) : 'sem dados');
    h += cartao('Captação líquida no mês', uc ? reais(uc[1]) : '—', uc ? rotMes(uc[0]) : 'sem dados');
    h += cartao('Captação líquida em 12 meses', c12 != null ? reais(c12) : '—', uc ? 'até ' + rotMes(uc[0]) : '');
    h += '</div>';
    h += painel('Captação líquida por mês' + selo('poupanca_captacao'), 'Barras azuis: entrou mais dinheiro do que saiu. Vermelhas: saiu mais do que entrou.', barras(cap, reais, { coluna: 'Captação líquida', rotulo: 'Captação líquida mensal da poupança' }));
    h += painel('Saldo', 'O saldo também cresce pelo rendimento creditado, não só por depósitos.', linhas([{ nome: 'Saldo', cor: '--pos', p: saldo }], reais, { rotulo: 'Saldo da poupança' }));
    h += '<p class="nota">O recorte por município (ESTBAN) e a abertura entre depósitos e retiradas ainda não foram carregados.</p>';
    return h;
  };
  const selo = (id) => (serie(id) && !serie(id).conferido ? '<span class="selo">código da série a validar</span>' : '');

  let classeFundos = 'Todas';
  ABAS.fundos = function () {
    const todas = (D.fundos && D.fundos.mensal) || [];
    if (!todas.length) return '<h2>Fundos</h2>' + vazio('Aguardando a primeira coleta do Informe Diário da CVM.');
    const classes = ['Todas'].concat(D.fundos.classes.filter((c) => todas.some((r) => r.classe === c)));
    const sel = todas.filter((r) => (classeFundos === 'Todas' ? r.classe !== SEM_CLASSE : r.classe === classeFundos)), meses = mesesFundos(), mf = meses[meses.length - 1];
    const porMes = (campo) => meses.map((m) => [m, sel.filter((r) => r.mes === m).reduce((a, r) => a + r[campo], 0)]);
    const liq = porMes('liquido_sem_cotas'), pl = porMes('pl_sem_cotas'), ul = ultimo(liq), l12 = soma12(liq);
    let h = '<h2>Fundos de investimento</h2><p class="lead">Informe Diário da CVM, somado por classe e por mês. Os valores excluem fundos de cotas, para não contar o mesmo dinheiro duas vezes.</p>';
    h += '<div class="controles"><label for="sel-classe">Classe</label><select id="sel-classe">' + classes.map((c) => '<option' + (c === classeFundos ? ' selected' : '') + '>' + esc(c) + '</option>').join('') + '</select></div><div class="grade">';
    h += cartao('Patrimônio', reais(ultimo(pl)[1]), rotMes(mf));
    h += cartao('Captação líquida no mês', reais(ul[1]), rotMes(mf) + (mf === new Date().toISOString().slice(0, 7) ? ', mês em andamento' : ''));
    h += cartao('Captação líquida em 12 meses', l12 != null ? reais(l12) : '—', 'até ' + rotMes(mf));
    h += '</div>';
    h += painel('Captação líquida por mês', 'Aplicações menos resgates.', barras(liq, reais, { coluna: 'Captação líquida', rotulo: 'Captação líquida mensal dos fundos' }));
    h += painel('Classes em ' + rotMes(mf), 'Entradas e saídas brutas incluem todos os fundos; patrimônio e captação líquida excluem fundos de cotas. Cotistas é soma de posições: quem tem três fundos conta três vezes.',
      tabela(['Classe', 'Patrimônio', 'Entradas', 'Saídas', 'Captação líquida', 'Cotistas', 'Fundos'], fundosMes(mf).sort((a, b) => b.pl_sem_cotas - a.pl_sem_cotas).map((r) => [r.classe, reais(r.pl_sem_cotas), reais(r.captacao), reais(r.resgate), reais(r.liquido_sem_cotas), inteiro(r.cotistas), inteiro(r.fundos)])));
    h += '<p class="nota">A opção "Todas" e o ranking não incluem a linha "Outros e não classificados": são fundos sem classe no cadastro, em geral em encerramento ou incorporação, cujos resgates distorcem o total. Método em validação: os totais ainda precisam ser conferidos contra o boletim mensal da ANBIMA. A classe Previdência usa a classificação ANBIMA registrada no cadastro da CVM. FIIs, FIDCs e FIPs têm informes próprios e ainda não entram.</p>';
    return h;
  };

  ABAS.bancarios = function () {
    const b = (D.manual && D.manual.bancarios) || [];
    let h = '<h2>CDB, LCI e LCA</h2><p class="lead">Estoque e captação dos títulos bancários, a partir das publicações públicas da ANBIMA.</p>';
    if (!b.length) return h + vazio('Ainda sem dados. A coleta automática da ANBIMA depende da leitura dos limites de uso sem contrato. Enquanto isso, os números podem ser digitados em <code>dados_manuais/titulos_bancarios.csv</code> e aparecem aqui na coleta seguinte.');
    const inst = Array.from(new Set(b.map((r) => r.instrumento))), cores = ['--pos', '--serie-2', '--serie-3'];
    h += painel('Estoque por instrumento', 'Em R$.', linhas(inst.slice(0, 3).map((n, i) => ({ nome: n, cor: cores[i], p: b.filter((r) => r.instrumento === n && r.estoque != null).map((r) => [r.mes, r.estoque]) })), reais));
    h += painel('Lançamentos', '', tabela(['Mês', 'Instrumento', 'Estoque', 'Captação líquida', 'Fonte'], b.slice().reverse().map((r) => [rotMes(r.mes), r.instrumento, reais(r.estoque), reais(r.captacao_liquida), r.fonte || ''])));
    return h;
  };

  ABAS.tesouro = function () {
    const m = tesouroMensal();
    if (!m.length) return '<h2>Tesouro Direto</h2>' + vazio('Aguardando a primeira coleta do Tesouro Transparente.');
    const u = m[m.length - 1], liq = m.filter((r) => r.liquido != null).map((r) => [r.mes, r.liquido]), est = (D.tesouro.estoque || []), ue = ultimo(est), l12 = soma12(liq);
    let h = '<h2>Tesouro Direto</h2><p class="lead">Vendas, resgates e estoque do programa. Vendas líquidas = vendas menos recompras e vencimentos. Fonte: Tesouro Transparente.</p><div class="grade">';
    h += cartao('Vendas no mês', reais(u.vendas), rotMes(u.mes));
    h += cartao('Vendas líquidas no mês', reais(u.liquido), rotMes(u.mes));
    h += cartao('Vendas líquidas em 12 meses', l12 != null ? reais(l12) : '—', 'até ' + rotMes(u.mes));
    h += cartao('Estoque', ue ? reais(ue[1]) : '—', ue ? rotMes(ue[0]) : 'ainda não carregado');
    h += '</div>';
    h += painel('Vendas líquidas por mês', 'Meses com grandes vencimentos podem ficar negativos mesmo com vendas altas.', barras(liq, reais, { coluna: 'Vendas líquidas', rotulo: 'Vendas líquidas mensais do Tesouro Direto' }));
    h += '<div class="duas">' + painel('Vendas por indexador', 'Em R$ por mês.', linhas([{ nome: 'Selic', cor: '--pos', p: m.map((r) => [r.mes, r.selic]) }, { nome: 'Inflação', cor: '--serie-2', p: m.map((r) => [r.mes, r.inflacao]) }, { nome: 'Prefixado', cor: '--serie-3', p: m.map((r) => [r.mes, r.prefixado]) }], reais, { n: 36, zero: true, rotulo: 'Vendas do Tesouro Direto por indexador' }));
    h += painel('Estoque', 'Valor total em poder dos investidores.', est.length ? linhas([{ nome: 'Estoque', cor: '--pos', p: est }], reais, { rotulo: 'Estoque do Tesouro Direto' }) : vazio('Estoque ainda não localizado no catálogo do Tesouro.')) + '</div>';
    return h;
  };

  ABAS.acoes = function () {
    const a = (D.manual && D.manual.acoes) || [];
    let h = '<h2>Ações</h2><p class="lead">Valor de mercado das empresas listadas e free float. É um saldo que varia com os preços; por isso não entra no ranking de captação.</p>';
    if (!a.length) return h + vazio('Ainda sem dados. A planilha pública de valor de mercado da B3 precisa ser lançada em <code>dados_manuais/acoes_valor_mercado.csv</code>; falta confirmar se ela traz o free float.');
    h += painel('Valor de mercado e free float', 'Em R$.', linhas([{ nome: 'Valor de mercado', cor: '--pos', p: a.filter((r) => r.valor_mercado != null).map((r) => [r.mes, r.valor_mercado]) }, { nome: 'Free float', cor: '--serie-2', p: a.filter((r) => r.free_float != null).map((r) => [r.mes, r.free_float]) }], reais));
    return h;
  };

  function itensRanking(mes) {
    const it = [];
    fundosMes(mes).filter((r) => r.classe !== SEM_CLASSE).forEach((r) => it.push({ nome: 'Fundos: ' + r.classe, valor: r.liquido_sem_cotas }));
    const p = valorEm(pontos('poupanca_captacao'), mes); if (p != null) it.push({ nome: 'Poupança', valor: p });
    const t = tesouroMensal().find((r) => r.mes === mes); if (t && t.liquido != null) it.push({ nome: 'Tesouro Direto', valor: t.liquido });
    ((D.manual && D.manual.bancarios) || []).filter((r) => r.mes === mes && r.captacao_liquida != null).forEach((r) => it.push({ nome: r.instrumento, valor: r.captacao_liquida }));
    return it;
  }
  let mesRanking = null;
  ABAS.ranking = function () {
    const atual = new Date().toISOString().slice(0, 7);
    const meses = Array.from(new Set(mesesFundos().concat(pontos('poupanca_captacao').map((x) => x[0]), tesouroMensal().map((r) => r.mes)))).sort().filter((m) => itensRanking(m).length >= 2).slice(-24);
    let h = '<h2>Quem recebe mais e quem recebe menos</h2><p class="lead">Captação líquida de cada ativo no mês: quanto dinheiro novo entrou, descontadas as saídas. Ações ficam fora, porque valor de mercado não mede entrada de dinheiro.</p>';
    if (!meses.length) return h + vazio('Aguardando dados de pelo menos duas fontes no mesmo mês.');
    if (!mesRanking || meses.indexOf(mesRanking) < 0) {
      const tipos = (m) => { const i = itensRanking(m); return (i.some((x) => x.nome === 'Poupança') ? 1 : 0) + (i.some((x) => x.nome === 'Tesouro Direto') ? 1 : 0) + (i.some((x) => x.nome.indexOf('Fundos') === 0) ? 1 : 0); };
      mesRanking = meses.slice().reverse().find((m) => m !== atual && tipos(m) === 3) || meses[meses.length - 1];
    }
    const it = itensRanking(mesRanking).sort((a, b) => b.valor - a.valor);
    h += '<div class="controles"><label for="sel-mes">Mês</label><select id="sel-mes">' + meses.slice().reverse().map((m) => '<option value="' + m + '"' + (m === mesRanking ? ' selected' : '') + '>' + rotMes(m) + (m === atual ? ' (em andamento)' : '') + '</option>').join('') + '</select></div>';
    if (it.length) h += '<div class="grade">' + cartao('Mais recebeu', it[0].nome, reais(it[0].valor)) + cartao('Menos recebeu', it[it.length - 1].nome, reais(it[it.length - 1].valor)) + '</div>';
    h += painel('Captação líquida em ' + rotMes(mesRanking), 'Do que mais recebeu para o que mais perdeu.', barrasH(it, reais));
    const ult = meses.slice(-12), nomes = Array.from(new Set([].concat.apply([], ult.map((m) => itensRanking(m).map((i) => i.nome)))));
    const grade = nomes.map((n) => ult.map((m) => { const x = itensRanking(m).find((i) => i.nome === n); return x ? x.valor : null; }));
    const max = Math.max.apply(null, [].concat.apply([], grade).filter((v) => v != null).map(Math.abs)) || 1;
    const cel = (v) => { if (v == null) return { html: '<td>—</td>' }; const f = Math.round(Math.min(1, Math.abs(v) / max) * 55); return { html: '<td style="background:color-mix(in srgb, var(' + (v >= 0 ? '--pos' : '--neg') + ') ' + f + '%, var(--meio))" data-dica="' + esc(reais(v)) + '">' + esc(nf(v / 1e3, 1).replace('-', '−')) + '</td>' }; };
    h += painel('Últimos 12 meses, em R$ bilhões', 'Azul: captação positiva. Vermelho: saída líquida. Quanto mais forte a cor, maior o valor.', tabela(['Ativo'].concat(ult.map(rotMes)), nomes.map((n, i) => [n].concat(grade[i].map(cel))), 'calor'));
    return h;
  };

  ABAS.externo = function () {
    const grupo = (g) => Object.keys((D.bcb && D.bcb.series) || {}).filter((id) => serie(id).grupo === g);
    const bloco = (ids) => ids.length ? '<div class="duas">' + ids.map((id) => { const s = serie(id), u = ultimo(s.pontos); return painel(esc(s.nome), 'SGS ' + s.codigo + '. Último: ' + dolares(u[1]) + ' em ' + rotMes(u[0]) + '.', barras(s.pontos, dolares, { coluna: 'US$', rotulo: s.nome })); }).join('') + '</div>' : vazio('Séries ainda não carregadas.');
    let h = '<h2>Capital externo</h2><p class="lead">Fluxos mensais do balanço de pagamentos, em dólares. Fonte: Banco Central.</p>';
    h += '<h3>Investimentos estrangeiros no Brasil</h3><p class="lead">Valores positivos: entrada líquida de recursos de não residentes.</p>' + bloco(grupo('externo_no_brasil'));
    h += '<h3>Investimentos de brasileiros no exterior</h3><p class="lead">Valores positivos: residentes aumentaram seus ativos lá fora (saída de recursos do país). Nos saldos líquidos, positivo indica mais saída de residentes do que entrada de estrangeiros.</p>' + bloco(grupo('brasileiros_no_exterior'));
    h += '<p class="nota">A posição (estoque) dos capitais brasileiros no exterior, do relatório CBE, ainda não foi carregada.</p>';
    return h;
  };

  /* ---------- navegação e inicialização ---------- */
  function mostrar(aba) {
    if (!ABAS[aba]) aba = 'macro';
    document.querySelectorAll('.abas button').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.aba === aba)));
    const main = $('#conteudo');
    try { main.innerHTML = ABAS[aba](); } catch (e) { main.innerHTML = vazio('Não foi possível montar esta aba: ' + esc(e.message)); }
    const sc = $('#sel-classe'); if (sc) sc.onchange = () => { classeFundos = sc.value; mostrar('fundos'); };
    const sm = $('#sel-mes'); if (sm) sm.onchange = () => { mesRanking = sm.value; mostrar('ranking'); };
  }
  function rodape() {
    const m = D.meta;
    if (!m) { $('#atualizacao').textContent = 'Aguardando a primeira coleta de dados.'; $('#fontes').innerHTML = vazio('Nenhuma coleta registrada ainda.'); return; }
    const quando = (iso) => (iso ? new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' }) : '—');
    $('#atualizacao').textContent = 'Última coleta: ' + quando(m.gerado_em) + '.';
    $('#fontes').innerHTML = tabela(['Fonte', 'Situação', 'Dado mais recente', 'Atualizado em', 'Avisos'], m.fontes.map((f) => [f.nome, f.ok ? 'OK' : 'Erro: ' + (f.erro || ''), f.referencia ? rotMes(f.referencia) : '—', quando(f.atualizado_em), (f.avisos || []).join(' | ') || '—']));
  }
  const dica = $('#dica');
  document.addEventListener('pointermove', (e) => {
    const alvo = e.target.closest ? e.target.closest('[data-dica]') : null;
    if (!alvo) { dica.hidden = true; return; }
    dica.textContent = alvo.getAttribute('data-dica'); dica.hidden = false;
    const r = dica.getBoundingClientRect();
    dica.style.left = Math.max(8, Math.min(window.innerWidth - r.width - 8, e.clientX + 14)) + 'px';
    dica.style.top = Math.max(8, e.clientY - r.height - 12) + 'px';
  });
  document.addEventListener('pointerleave', () => { dica.hidden = true; });
  document.querySelectorAll('.abas button').forEach((b) => b.addEventListener('click', () => { location.hash = b.dataset.aba; mostrar(b.dataset.aba); }));
  window.addEventListener('hashchange', () => mostrar(location.hash.slice(1)));

  async function carregar() {
    if (window.DADOS) { Object.assign(D, window.DADOS); return; }
    await Promise.all(Object.keys(D).map((n) => fetch('data/' + n + '.json', { cache: 'no-store' }).then((r) => (r.ok ? r.json() : null)).then((j) => { D[n] = j; }).catch(() => { D[n] = null; })));
  }
  carregar().then(() => { rodape(); mostrar(location.hash.slice(1) || 'macro'); });
})();

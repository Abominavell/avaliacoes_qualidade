from io import BytesIO
import os

from django.http import HttpResponse
from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

from .models import AvaliacaoFornecedor

_DEFAULT_LOGO_CANDIDATES = [
    os.path.join(str(getattr(settings, "BASE_DIR", "")), "assets", "iadvh_logo.png"),
]


def _format_int_pt_br(value):
    try:
        return f"{int(value):,}".replace(",", ".")
    except Exception:
        return str(value)


def _build_avaliacao_story(avaliacao):
    """
    Constrói o conteúdo de uma avaliação com layout moderno (estilo dashboard).
    """
    styles = getSampleStyleSheet()

    # Tema (cores suaves e consistentes)
    C_PRIMARY = colors.HexColor("#1b5e20")
    C_ACCENT = colors.HexColor("#2e7d32")
    C_TEXT = colors.HexColor("#263238")
    C_MUTED = colors.HexColor("#607d8b")
    C_BORDER = colors.HexColor("#e0e0e0")
    C_BG = colors.HexColor("#f7f9f7")
    C_BG2 = colors.HexColor("#ffffff")
    C_SECTION_BG = colors.HexColor("#eef5ef")

    secao_titulo_style = ParagraphStyle(
        "SecaoTitulo",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10,
        textColor=C_PRIMARY,
        spaceAfter=6,
        spaceBefore=8,
    )

    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=8.2,
        textColor=C_TEXT,
        leading=10.6,
    )

    body_muted_style = ParagraphStyle(
        "BodyMuted",
        parent=body_style,
        textColor=C_MUTED,
        fontSize=7.8,
        leading=10.0,
    )

    body_center_style = ParagraphStyle(
        "BodyCenter",
        parent=body_style,
        alignment=TA_CENTER,
    )

    body_muted_center_style = ParagraphStyle(
        "BodyMutedCenter",
        parent=body_muted_style,
        alignment=TA_CENTER,
    )

    label_style = ParagraphStyle(
        "Label",
        parent=body_style,
        fontName="Helvetica-Bold",
        textColor=colors.HexColor("#455a64"),
    )

    label_center_style = ParagraphStyle(
        "LabelCenter",
        parent=label_style,
        alignment=TA_CENTER,
    )

    # Largura útil do conteúdo (A4 210mm - margens 16mm/16mm = 178mm)
    CONTENT_W = 178 * mm

    def _section_title(text):
        # Faixa suave com título (melhor hierarquia visual)
        t = Table([[Paragraph(text, secao_titulo_style)]], colWidths=[CONTENT_W], hAlign="CENTER")
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), C_SECTION_BG),
                    ("BOX", (0, 0), (-1, -1), 0.5, C_BORDER),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        return t

    def _kv_table(rows):
        # Tabela key/value moderna, com zebra e bordas leves
        data = [[Paragraph(str(k), label_style), Paragraph(str(v) if v is not None else "—", body_style)] for k, v in rows]
        t = Table(data, colWidths=[44 * mm, 126 * mm], hAlign="LEFT")
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), C_BG2),
                    ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.HexColor("#ffffff"), C_BG]),
                    ("TEXTCOLOR", (0, 0), (-1, -1), C_TEXT),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LINEBELOW", (0, 0), (-1, -1), 0.35, C_BORDER),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        return t

    story = []

    # Identificação em tabela 2 colunas
    from django.utils import formats

    contrato_codigo = getattr(avaliacao.contrato, "codigo_contrato", avaliacao.contrato_id)
    fornecedor_nome = getattr(avaliacao.fornecedor, "nome_fantasia", avaliacao.fornecedor_id)
    objeto_contrato = getattr(avaliacao.contrato, "nome_contrato", "")
    setor = getattr(getattr(avaliacao.avaliador, "perfil", None), "setor", "")
    cargo = getattr(getattr(avaliacao.avaliador, "perfil", None), "cargo", "")

    classificacao = avaliacao.classificacao
    classificacao_color = colors.HexColor("#2e7d32")
    if classificacao == "INSUFICIENTE":
        classificacao_color = colors.HexColor("#c62828")
    elif classificacao == "INSATISFATÓRIO":
        classificacao_color = colors.HexColor("#e65100")
    elif classificacao == "SATISFATÓRIO COM RESTRIÇÕES":
        classificacao_color = colors.HexColor("#f9a825")
    elif classificacao == "SATISFATÓRIO":
        classificacao_color = colors.HexColor("#1565c0")

    # Bloco de identificação (organizado e legível)
    periodo = (
        f"{formats.date_format(avaliacao.periodo_inicio, 'd/m/Y')} a "
        f"{formats.date_format(avaliacao.periodo_fim, 'd/m/Y')}"
    )
    story.append(_section_title("IDENTIFICAÇÃO"))
    # Identificação em 2 colunas (UMA tabela 4 colunas para alinhar perfeitamente)
    left_rows = [
        ("Fornecedor", fornecedor_nome),
        ("CNPJ", getattr(avaliacao.fornecedor, "cnpj", "") or "—"),
        ("Nº do Contrato", contrato_codigo),
        ("Objeto do Contrato", objeto_contrato or "—"),
        ("", ""),
    ]
    right_rows = [
        ("Fiscal do Contrato", avaliacao.fiscal_contrato or "—"),
        ("Cargo", cargo or "—"),
        ("Setor", setor or "—"),
        ("Período", periodo),
    ]

    ident_rows = []
    for (lk, lv), (rk, rv) in zip(left_rows, right_rows):
        ident_rows.append(
            [
                Paragraph(str(lk), label_style),
                Paragraph(str(lv) if lv is not None else "—", body_style),
                Paragraph(str(rk), label_style) if rk else Paragraph("", body_style),
                Paragraph(str(rv) if rv is not None else "—", body_style) if rv else Paragraph("", body_style),
            ]
        )

    ident_table = Table(
        ident_rows,
        # UI: rótulos mais estreitos, valores mais largos (melhor distribuição)
        colWidths=[29 * mm, 60 * mm, 29 * mm, 60 * mm],
        hAlign="CENTER",
    )
    ident_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), C_BG2),
                ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.HexColor("#ffffff"), C_BG]),
                ("TEXTCOLOR", (0, 0), (-1, -1), C_TEXT),
                # UI: divisórias bem definidas + conteúdo centralizado
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.35, C_BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("BOX", (0, 0), (-1, -1), 0.6, C_BORDER),
            ]
        )
    )
    story.append(ident_table)
    story.append(Spacer(1, 3 * mm))

    # Critérios CT81 (tabela tipo dashboard)
    nota_labels = {
        0: "Péssimo - 0%",
        25: "Ruim - 25%",
        50: "Bom - 50%",
        100: "Ótimo - 100%",
    }
    criterios = [
        ("A1", "Conformidade do Objeto", avaliacao.ct81_a1, 7),
        ("A2", "Pontualidade na prestação do objeto contratado", avaliacao.ct81_a2, 7),
        ("A3", "Conformidade com as documentações exigidas", avaliacao.ct81_a3, 5),
        ("B1", "Clareza nas informações prestadas", avaliacao.ct81_b1, 3),
        ("B2", "Disponibilidade para atender dúvidas e reclamações", avaliacao.ct81_b2, 3),
        ("C1", "Prontidão e disposição para agir rapidamente e de maneira eficaz", avaliacao.ct81_c1, 1),
    ]

    story.append(_section_title("CRITÉRIOS DE AVALIAÇÃO (CT81)"))
    story.append(Spacer(1, 1 * mm))
    header = [
        Paragraph("Item", label_style),
        Paragraph("Descrição", label_style),
        Paragraph("Nota", label_center_style),
        Paragraph("Resultado", label_center_style),
    ]
    rows = [header]
    for item, descricao, nota, peso in criterios:
        label = nota_labels.get(nota, str(nota))
        contribuicao = (nota or 0) * peso
        rows.append(
            [
                Paragraph(item, label_style),
                Paragraph(descricao, body_style),
                Paragraph(label, body_muted_center_style),
                Paragraph(_format_int_pt_br(contribuicao), label_center_style),
            ]
        )

    crit_table = Table(
        rows,
        colWidths=[14 * mm, 108 * mm, 32 * mm, 24 * mm],
        hAlign="CENTER",
    )
    crit_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8f5e9")),
                ("TEXTCOLOR", (0, 0), (-1, 0), C_PRIMARY),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 1), (-1, -1), 8),
                # UI: texto à esquerda, números à direita, item centralizado
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
                ("ALIGN", (1, 0), (1, -1), "LEFT"),
                ("ALIGN", (2, 0), (3, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, C_BG]),
                ("BOX", (0, 0), (-1, -1), 0.6, C_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#e6eee6")),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(crit_table)
    story.append(Spacer(1, 4 * mm))

    # Resultado em "cards"
    story.append(_section_title("RESULTADO DA AVALIAÇÃO"))
    story.append(Spacer(1, 1.5 * mm))

    pontuacao = _format_int_pt_br(avaliacao.pontuacao_total)
    result_data = [
        [
            Paragraph("Pontuação Total", body_muted_style),
            Paragraph("Classificação", body_muted_style),
        ],
        [
            Paragraph(f"<b>{pontuacao}</b> pts", ParagraphStyle("Big", parent=body_style, fontSize=12, leading=14)),
            Paragraph(f"<font color='white'><b>{classificacao}</b></font>", body_style),
        ],
    ]
    result_table = Table(result_data, colWidths=[89 * mm, 89 * mm], hAlign="CENTER")
    result_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ffffff")),
                ("BACKGROUND", (0, 1), (0, 1), colors.HexColor("#ffffff")),
                ("BACKGROUND", (1, 1), (1, 1), classificacao_color),
                ("TEXTCOLOR", (0, 0), (-1, 0), C_MUTED),
                # UI: rótulos à esquerda; valor numérico à esquerda; badge centralizada
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
                ("ALIGN", (1, 0), (1, 0), "LEFT"),
                ("ALIGN", (1, 1), (1, 1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOX", (0, 0), (-1, -1), 0.6, C_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.25, C_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(result_table)

    # Comentários
    if avaliacao.observacoes:
        story.append(Spacer(1, 4 * mm))
        story.append(_section_title("COMENTÁRIOS"))
        story.append(Spacer(1, 1.5 * mm))
        obs = Table(
            [[Paragraph(avaliacao.observacoes.replace("\n", "<br/>"), body_style)]],
            colWidths=[CONTENT_W],
            hAlign="CENTER",
        )
        obs.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), C_BG),
                    ("BOX", (0, 0), (-1, -1), 0.6, C_BORDER),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(obs)

    # Legenda (mesmo formato da Identificação: tabela 2 colunas)
    story.append(Spacer(1, 5 * mm))
    story.append(_section_title("LEGENDA"))
    story.append(Spacer(1, 1.5 * mm))
    legenda_text = (
        "Escala: 0 - Péssimo 25 - Ruim 50 - Bom 100 - Ótimo.<br/>"
        "0–1.000 Insatisfatório | 1.001–1.299 Satisfatório Com Restrições | 1.300–2.000 "
        "Satisfatório | 2.001–2.600 Excelente"
    )
    story.append(
        Table(
            [[Paragraph(legenda_text, body_muted_style)]],
            colWidths=[CONTENT_W],
            hAlign="CENTER",
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), C_BG),
                    ("BOX", (0, 0), (-1, -1), 0.6, C_BORDER),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            ),
        )
    )

    return story


def gerar_pdf_avaliacoes(request, avaliacoes):
    """
    Gera um PDF com layout moderno e bem estruturado, uma página por avaliação.
    """
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        # margem maior para acomodar o cabeçalho fixo (modelo IADVH)
        topMargin=54 * mm,
        bottomMargin=14 * mm,
    )

    from django.utils import timezone

    generated_at = timezone.localtime(timezone.now())
    generated_at_str = generated_at.strftime("%d/%m/%Y %H:%M")

    def _display_user(req):
        u = getattr(req, "user", None)
        if not u or not getattr(u, "is_authenticated", False):
            return "anonymous"
        perfil = getattr(u, "perfil", None)
        nome = None
        if perfil and getattr(perfil, "nome_completo", None):
            nome = perfil.nome_completo
        else:
            try:
                nome = u.get_full_name() or u.username
            except Exception:
                nome = getattr(u, "username", None) or "anonymous"
        return str(nome).strip() or "anonymous"

    def _draw_header(canvas_obj, doc_obj):
        """
        Cabeçalho fixo em todas as páginas (modelo semelhante ao IADVH).
        """
        canvas_obj.saveState()

        top = A4[1]

        # Configurações (podem ser sobrescritas no settings.py)
        header = getattr(settings, "RELATORIO_CABECALHO", {}) or {}
        instituicao_linhas = header.get(
            "instituicao_linhas",
            [
                "INSTITUTO DE APOIO AO DESENVOLVIMENTO DA VIDA HUMANA",
                "RUA ITAPECURU, PONTA DO FAROL, EDIFICIO BIADENE HOME, 9 ANDAR, 44",
                "CNPJ: 21.843.341/0001-07",
                "São Luís-MA, CEP: 65077-470",
            ],
        )
        logo_path = header.get("logo_path")  # ex: r\"C:\\...\\logo.png\"
        if not logo_path:
            for candidate in _DEFAULT_LOGO_CANDIDATES:
                if candidate and os.path.exists(candidate):
                    logo_path = candidate
                    break

        # Header full-width (sem bordas laterais)
        pad_x = 6 * mm

        top_block_h = 34 * mm
        band_h = 8 * mm
        y_top_block_bottom = top - top_block_h

        # Tamanhos/áreas do cabeçalho
        logo_w = 30 * mm
        logo_h = 30 * mm

        # Logo colada à esquerda; texto do instituto centralizado na página.
        logo_x = pad_x
        center_x = A4[0] / 2

        line_gap = 4.0 * mm
        n_lines = max(1, len(instituicao_linhas))

        # Centraliza verticalmente o bloco do instituto no top_block
        header_mid_y = top - (top_block_h / 2)
        text_y = header_mid_y + ((n_lines - 1) * line_gap / 2) + (1.0 * mm)

        block_top = text_y
        block_bottom = text_y - ((n_lines - 1) * line_gap)
        block_center_y = (block_top + block_bottom) / 2
        # ajuste fino: subir um pouco a logo
        logo_y = block_center_y - (logo_h / 2) + (5 * mm)

        drew_logo = False
        try:
            if logo_path:
                # aceita caminho relativo ao BASE_DIR
                if not os.path.isabs(logo_path):
                    logo_path = os.path.join(getattr(settings, "BASE_DIR", ""), logo_path)
                if os.path.exists(logo_path):
                    canvas_obj.drawImage(
                        logo_path,
                        logo_x,
                        logo_y,
                        width=logo_w,
                        height=logo_h,
                        preserveAspectRatio=True,
                        # A imagem já foi tratada com transparência (alpha)
                        mask="auto",
                    )
                    drew_logo = True
        except Exception:
            drew_logo = False

        # Caso não tenha logo, desenha um placeholder discreto
        if not drew_logo:
            canvas_obj.setStrokeColor(colors.HexColor("#c8e6c9"))
            canvas_obj.setFillColor(colors.white)
            canvas_obj.rect(logo_x, logo_y, logo_w, logo_h, stroke=1, fill=1)
            canvas_obj.setFillColor(colors.HexColor("#2e7d32"))
            canvas_obj.setFont("Helvetica-Bold", 9)
            canvas_obj.drawCentredString(logo_x + logo_w / 2, logo_y + 7 * mm, "IADVH")

        canvas_obj.setFillColor(colors.black)
        canvas_obj.setFont("Helvetica-Bold", 9.3)
        canvas_obj.drawCentredString(center_x, text_y, str(instituicao_linhas[0]))
        canvas_obj.setFont("Helvetica", 8.1)
        canvas_obj.setFillColor(colors.HexColor("#37474f"))
        for idx, line in enumerate(instituicao_linhas[1:], start=1):
            canvas_obj.drawCentredString(center_x, text_y - idx * line_gap, str(line))

        # Faixa verde clara com título centralizado
        canvas_obj.setFillColor(colors.HexColor("#e8f5e9"))
        canvas_obj.rect(0, y_top_block_bottom - band_h, A4[0], band_h, stroke=0, fill=1)
        canvas_obj.setFillColor(colors.HexColor("#1b5e20"))
        canvas_obj.setFont("Helvetica-Bold", 12)
        canvas_obj.drawCentredString(A4[0] / 2, y_top_block_bottom - band_h + 2.6 * mm, "AVALIAÇÃO DE FORNECEDORES")

        # Linha separadora abaixo da faixa
        canvas_obj.setStrokeColor(colors.HexColor("#1b5e20"))
        canvas_obj.setLineWidth(0.6)
        canvas_obj.line(0, y_top_block_bottom - band_h, A4[0], y_top_block_bottom - band_h)

        canvas_obj.restoreState()

    def _draw_footer(canvas_obj, doc_obj):
        canvas_obj.saveState()
        canvas_obj.setStrokeColor(colors.HexColor("#e0e0e0"))
        canvas_obj.setLineWidth(0.5)
        canvas_obj.line(
            doc_obj.leftMargin,
            15 * mm,
            A4[0] - doc_obj.rightMargin,
            15 * mm,
        )
        canvas_obj.setFont("Helvetica", 8)
        user = _display_user(request)
        ts = generated_at_str
        canvas_obj.setFillColor(colors.HexColor("#777777"))
        canvas_obj.drawString(doc_obj.leftMargin, 10 * mm, f"Gerado por: {user} em {ts}")
        canvas_obj.drawRightString(
            A4[0] - doc_obj.rightMargin,
            10 * mm,
            f"Página {doc_obj.page}",
        )
        canvas_obj.restoreState()

    def _draw_header_footer(canvas_obj, doc_obj):
        _draw_header(canvas_obj, doc_obj)
        _draw_footer(canvas_obj, doc_obj)

    story = []
    for idx, av in enumerate(avaliacoes):
        story.extend(_build_avaliacao_story(av))
        if idx < len(avaliacoes) - 1:
            story.append(PageBreak())

    doc.build(
        story,
        onFirstPage=_draw_header_footer,
        onLaterPages=_draw_header_footer,
    )
    pdf_value = buffer.getvalue()
    buffer.close()

    response = HttpResponse(pdf_value, content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="relatorio_avaliacoes.pdf"'
    return response


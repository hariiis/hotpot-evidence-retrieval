-- The Markdown source already includes manual section numbers. Quarto's
-- number-sections option adds the canonical numbers at render time, so this
-- filter removes only the rendered manual prefix and promotes the report's
-- headings one level below the document title. The source text stays intact.

local document_title = "HotpotQA 证据检索"

function Header(header)
  local text = pandoc.utils.stringify(header.content)

  if header.level == 1 and text == document_title then
    return {}
  end

  if header.level >= 2 then
    local normalized = text:gsub("^%s*%d+[%d%.]*%s+", "")

    if FORMAT:match("html") and normalized == "方法" then
      normalized = "Methods"
    end

    header.level = header.level - 1
    header.content = pandoc.Inlines({ pandoc.Str(normalized) })
  end

  return header
end

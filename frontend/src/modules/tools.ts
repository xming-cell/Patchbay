import claudeLogo from '../assets/logos/claude.svg'

export interface ToolDefinition {
  id: string
  name: string
  logo: string
  monogram: string
}

export const claudeCodeTool: ToolDefinition = {
  id: 'claude_code',
  name: 'Claude Code',
  logo: claudeLogo,
  monogram: 'C',
}

export const tools: ToolDefinition[] = [claudeCodeTool]

export const defaultTool = claudeCodeTool

export function toolById(id: string): ToolDefinition | undefined {
  return tools.find((tool) => tool.id === id)
}

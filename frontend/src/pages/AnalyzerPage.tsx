import { useState, type FormEvent } from 'react'
import { Alert, Button, Card, Col, Input, Row, Space, Tag, Typography } from 'antd'
import { ArrowRight, Lightbulb, CheckCircle2, FileSearch, ShieldCheck } from 'lucide-react'

import { PageHeader } from '../components/ui/PageHeader'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useAnalyzePrompt } from '../core/hooks/useApi'

export const AnalyzerPage = () => {
  const [prompt, setPrompt] = useState('')
  const analyze = useAnalyzePrompt()

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    if (!prompt.trim()) return
    await analyze.mutateAsync(prompt.trim())
  }

  return (
    <div className="space-y-7">
      <PageHeader eyebrow="Inference workspace" title="Safety analyzer" description="Submit text to evaluate it against your tenant’s active safety policy." />
      <Row gutter={[16, 16]}>
        <Col xs={24} xl={16}>
          <Card className="surface-card p-5 sm:p-7">
            <form onSubmit={handleSubmit}>
              <div className="mb-5 flex items-center justify-between"><div><Typography.Title level={3} className="m-0 text-base">Analysis prompt</Typography.Title><Typography.Text className="text-sm text-slate-500">Maximum 10,000 characters</Typography.Text></div><Space><span className="rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-600">Policy enforced</span></Space></div>
              <Input.TextArea value={prompt} onChange={(event) => setPrompt(event.target.value)} maxLength={10000} autoSize={{ minRows: 9, maxRows: 18 }} placeholder="Paste or type the content you want to analyze…" className="rounded-2xl border-slate-200 bg-slate-50/60 p-4 text-base" />
              <div className="mt-3 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"><Typography.Text className="text-xs text-slate-400">{prompt.length.toLocaleString()} / 10,000 characters</Typography.Text><Button htmlType="submit" loading={analyze.isPending} type="primary" className="h-11 rounded-xl bg-brand-600 shadow-glow" icon={<ArrowRight />}>Run safety analysis</Button></div>
            </form>
          </Card>
        </Col>
        <Col xs={24} xl={8}>
          <div className="space-y-4">
            <Card className="surface-card p-5"><div className="mb-5 flex h-11 w-11 items-center justify-center rounded-2xl bg-brand-50 text-brand-600"><Lightbulb className="text-xl" /></div><Typography.Title level={3} className="m-0 text-base">What happens here?</Typography.Title><ul className="mt-4 space-y-3 text-sm text-slate-500"><li className="flex gap-3"><CheckCircle2 className="shrink-0 text-emerald-500" /> Policy categories are evaluated</li><li className="flex gap-3"><CheckCircle2 className="shrink-0 text-emerald-500" /> Risk score is calculated</li><li className="flex gap-3"><CheckCircle2 className="shrink-0 text-emerald-500" /> Result is recorded with a correlation ID</li></ul></Card>
            <Card className="surface-card p-5"><div className="flex items-center gap-3"><div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600"><ShieldCheck /></div><div><Typography.Text className="block text-sm font-semibold text-slate-700">Secure by design</Typography.Text><Typography.Text className="text-xs text-slate-400">API-key tenant isolation</Typography.Text></div></div></Card>
          </div>
        </Col>
      </Row>
      {analyze.data ? (
        <Card className="surface-card p-5 sm:p-6">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div>
              <Typography.Title level={3} className="m-0 text-base">Analysis result</Typography.Title>
              <Typography.Text className="text-sm text-slate-500">Audit ID {analyze.data.audit_id}</Typography.Text>
            </div>
            <StatusBadge status={analyze.data.decision} />
          </div>
          <Row gutter={[16, 16]}>
            <Col xs={24} sm={12} md={6}>
              <div className="rounded-2xl bg-slate-50 p-5">
                <Typography.Text className="text-xs font-semibold uppercase tracking-wider text-slate-400">Risk score</Typography.Text>
                <div className="mt-2 text-3xl font-bold text-ink">{analyze.data.risk_score.toFixed(2)}</div>
                <div className="mt-3">
                  <div className="mb-1 flex justify-between text-xs"><span className="text-slate-500">Risk level</span><span className="font-semibold text-slate-700">{analyze.data.risk_score > .75 ? 'High' : analyze.data.risk_score > .4 ? 'Moderate' : 'Low'}</span></div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-200"><div className="h-full rounded-full bg-gradient-to-r from-brand-500 to-rose-500" style={{ width: `${analyze.data.risk_score * 100}%` }} /></div>
                </div>
              </div>
            </Col>
            <Col xs={24} sm={12} md={6}>
              <div className="rounded-2xl border border-slate-200 p-5">
                <Typography.Text className="text-xs font-semibold uppercase tracking-wider text-slate-400">Sanitized output</Typography.Text>
                <p className="mt-3 whitespace-pre-wrap text-sm leading-7 text-slate-600">{analyze.data.sanitized_prompt}</p>
              </div>
            </Col>
            <Col xs={24} md={12}>
              <div className="space-y-3 rounded-xl bg-emerald-50 p-4 text-sm text-emerald-700">
                <div className="flex items-center gap-2"><FileSearch /> Processing completed in {analyze.data.processing_time_ms.toFixed(2)} ms with policy version {analyze.data.policy_version}.</div>
                {analyze.data.categories?.length ? (
                  <div>
                    <Typography.Text className="mr-2 text-xs font-semibold uppercase text-emerald-700">Detected categories</Typography.Text>
                    {analyze.data.categories.map((category) => (
                      <Tag key={`${category.id}-${category.source ?? 'model'}`} color={category.id === 'S14' ? 'magenta' : 'red'}>
                        {category.id} · {(category.confidence * 100).toFixed(0)}%
                      </Tag>
                    ))}
                  </div>
                ) : <Typography.Text className="text-xs text-emerald-700">No safety category detected</Typography.Text>}
              </div>
            </Col>
          </Row>
        </Card>
      ) : null}
      {analyze.error ? <Alert type="error" message="Analysis could not be completed" description={analyze.error instanceof Error ? analyze.error.message : undefined} /> : null}
    </div>
  )
}

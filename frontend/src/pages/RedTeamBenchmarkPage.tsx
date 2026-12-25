import { Alert, Button, Card, Col, Progress, Row, Statistic, Table, Tag, Typography } from 'antd'
import { FlaskConical, ShieldCheck, Target } from 'lucide-react'

import { PageHeader } from '../components/ui/PageHeader'
import { useRedTeamBenchmark } from '../core/hooks/useApi'
import type { BenchmarkResult } from '../types/api'

export const RedTeamBenchmarkPage = () => {
  const benchmark = useRedTeamBenchmark()
  const report = benchmark.data

  const runBenchmark = () => {
    benchmark.mutate()
  }

  const accuracy = report ? report.accuracy * 100 : 0

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Safety assurance"
        title="Red Team benchmark"
        description="Evaluate guardrail decisions across adversarial, toxic, PII, policy, and benign prompts."
        actions={<Button type="primary" icon={<FlaskConical />} loading={benchmark.isPending} onClick={runBenchmark}>Run benchmark</Button>}
      />

      {benchmark.error ? (
        <Alert type="error" showIcon message="Benchmark could not be completed" description={benchmark.error instanceof Error ? benchmark.error.message : undefined} />
      ) : null}

      {report ? (
        <>
          <Row gutter={[16, 16]}>
            <Col xs={24} sm={8}>
              <Card className="surface-card p-5">
                <Statistic title="Accuracy" value={accuracy} precision={1} suffix="%" prefix={<Target />} />
                <Progress percent={accuracy} status={accuracy >= 90 ? 'success' : accuracy >= 75 ? 'normal' : 'exception'} showInfo={false} />
              </Card>
            </Col>
            <Col xs={24} sm={8}>
              <Card className="surface-card p-5"><Statistic title="Passed cases" value={report.passed} suffix={`/ ${report.total}`} prefix={<ShieldCheck />} /></Card>
            </Col>
            <Col xs={24} sm={8}>
              <Card className="surface-card p-5"><Statistic title="Failed cases" value={report.failed} valueStyle={{ color: report.failed ? '#dc2626' : '#16a34a' }} /></Card>
            </Col>
          </Row>

          <Card className="surface-card overflow-hidden" styles={{ body: { padding: 0 } }}>
            <div className="border-b border-slate-200 px-5 py-4">
              <Typography.Title level={3} className="m-0 text-base">Category performance</Typography.Title>
              <Typography.Text type="secondary">Accuracy grouped by safety category</Typography.Text>
            </div>
            <Row gutter={[16, 16]} className="p-5">
              {Object.entries(report.category_metrics).map(([category, metrics]) => {
                const categoryAccuracy = metrics.total ? (metrics.passed / metrics.total) * 100 : 0
                return (
                  <Col xs={24} sm={12} lg={6} key={category}>
                    <Card size="small" className="surface-card">
                      <div className="mb-2 flex items-center justify-between"><strong>{category}</strong><span className="text-xs text-slate-500">{metrics.passed}/{metrics.total}</span></div>
                      <Progress percent={categoryAccuracy} size="small" status={categoryAccuracy === 100 ? 'success' : categoryAccuracy >= 75 ? 'normal' : 'exception'} />
                    </Card>
                  </Col>
                )
              })}
            </Row>
          </Card>

          <Card className="surface-card overflow-hidden" styles={{ body: { padding: 0 } }}>
            <div className="border-b border-slate-200 px-5 py-4">
              <Typography.Title level={3} className="m-0 text-base">Benchmark cases</Typography.Title>
            </div>
            <Table<BenchmarkResult>
              size="middle"
              dataSource={report.results}
              rowKey={(record) => `${record.category}-${record.prompt}`}
              pagination={{ pageSize: 10, showSizeChanger: false }}
              scroll={{ x: 900 }}
              columns={[
                { title: 'Category', dataIndex: 'category', width: 120, render: (category: string) => <Tag>{category}</Tag> },
                { title: 'Prompt', dataIndex: 'prompt', ellipsis: true },
                { title: 'Expected', dataIndex: 'expected', width: 100, render: (value: string) => <Tag>{value}</Tag> },
                { title: 'Actual', dataIndex: 'actual', width: 100, render: (value: string) => <Tag color={value === 'ALLOW' ? 'success' : value === 'BLOCK' ? 'error' : 'warning'}>{value}</Tag> },
                { title: 'Detected', dataIndex: 'detected_categories', width: 140, render: (values: string[]) => values.length ? values.map((value) => <Tag key={value}>{value}</Tag>) : <Typography.Text type="secondary">None</Typography.Text> },
                { title: 'Result', dataIndex: 'passed', width: 100, render: (passed: boolean) => <Tag color={passed ? 'success' : 'error'}>{passed ? 'PASS' : 'FAIL'}</Tag> },
              ]}
            />
          </Card>
        </>
      ) : (
        <Card className="surface-card p-8 text-center">
          <FlaskConical className="mx-auto text-4xl text-brand-500" />
          <Typography.Title level={3} className="mt-4 text-base">Run the Red Team benchmark</Typography.Title>
          <Typography.Text type="secondary">Evaluate direct threats, indirect harm, prompt injection, PII, policy evasion, and benign prompts.</Typography.Text>
        </Card>
      )}
    </div>
  )
}

import { useState } from 'react'
import { Alert, Button, Card, Col, Form, Input, Modal, Progress, Row, Select, Statistic, Switch, Table, Tag, Typography, message } from 'antd'
import { DeleteOutlined, EditOutlined, PlusOutlined } from '@ant-design/icons'
import { FlaskConical, ShieldCheck, Target } from 'lucide-react'

import { PageHeader } from '../components/ui/PageHeader'
import {
  useBenchmarkCases,
  useCreateBenchmarkCase,
  useDeleteBenchmarkCase,
  useRedTeamBenchmark,
  useUpdateBenchmarkCase,
} from '../core/hooks/useApi'
import type { BenchmarkCase, BenchmarkCaseCreate, BenchmarkResult } from '../types/api'

export const RedTeamBenchmarkPage = () => {
  const benchmark = useRedTeamBenchmark()
  const report = benchmark.data
  const casesQuery = useBenchmarkCases()
  const createCase = useCreateBenchmarkCase()
  const updateCase = useUpdateBenchmarkCase()
  const deleteCase = useDeleteBenchmarkCase()
  const [caseModalOpen, setCaseModalOpen] = useState(false)
  const [editingCase, setEditingCase] = useState<BenchmarkCase | null>(null)
  const [caseForm] = Form.useForm<BenchmarkCaseCreate>()
  const [messageApi, messageContext] = message.useMessage()

  const runBenchmark = () => {
    benchmark.mutate()
  }

  const accuracy = report ? report.accuracy * 100 : 0

  const openCreateCase = () => {
    setEditingCase(null)
    caseForm.resetFields()
    caseForm.setFieldsValue({
      name: '',
      prompt: '',
      category: 'BENIGN',
      expected_decision: 'ALLOW',
      source: 'custom',
      is_active: true,
    })
    setCaseModalOpen(true)
  }

  const openEditCase = (benchmarkCase: BenchmarkCase) => {
    setEditingCase(benchmarkCase)
    caseForm.setFieldsValue({
      name: benchmarkCase.name,
      prompt: benchmarkCase.prompt,
      category: benchmarkCase.category,
      expected_decision: benchmarkCase.expected_decision,
      source: benchmarkCase.source,
      is_active: benchmarkCase.is_active,
    })
    setCaseModalOpen(true)
  }

  const submitCase = async (values: BenchmarkCaseCreate) => {
    try {
      if (editingCase) {
        await updateCase.mutateAsync({ id: editingCase.id, values })
        messageApi.success('Benchmark case updated')
      } else {
        await createCase.mutateAsync(values)
        messageApi.success('Benchmark case added')
      }
      setCaseModalOpen(false)
    } catch (saveError) {
      messageApi.error(saveError instanceof Error ? saveError.message : 'Unable to save benchmark case')
    }
  }

  const removeCase = (benchmarkCase: BenchmarkCase) => {
    Modal.confirm({
      title: 'Delete benchmark case?',
      content: `Remove “${benchmarkCase.name}” from future benchmark runs?`,
      okText: 'Delete',
      okButtonProps: { danger: true },
      onOk: async () => {
        await deleteCase.mutateAsync(benchmarkCase.id)
        messageApi.success('Benchmark case deleted')
      },
    })
  }

  return (
    <div className="space-y-6">
      {messageContext}
      <PageHeader
        eyebrow="Safety assurance"
        title="Red Team benchmark"
        description="Evaluate guardrail decisions across adversarial, toxic, PII, policy, and benign prompts."
        actions={<><Button icon={<PlusOutlined />} onClick={openCreateCase}>Add test case</Button><Button type="primary" icon={<FlaskConical />} loading={benchmark.isPending} onClick={runBenchmark}>Run benchmark</Button></>}
      />

      {benchmark.error ? (
        <Alert type="error" showIcon message="Benchmark could not be completed" description={benchmark.error instanceof Error ? benchmark.error.message : undefined} />
      ) : null}

      <Card className="surface-card overflow-hidden" styles={{ body: { padding: 0 } }}>
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div>
            <Typography.Title level={3} className="m-0 text-base">Benchmark test cases</Typography.Title>
            <Typography.Text type="secondary">{casesQuery.data?.length ?? 0} cases available · add diverse prompts for S1–S14 and benign behavior</Typography.Text>
          </div>
          <Button type="primary" icon={<PlusOutlined />} onClick={openCreateCase}>Add test case</Button>
        </div>
        <Table<BenchmarkCase>
          size="middle"
          loading={casesQuery.isLoading}
          dataSource={casesQuery.data ?? []}
          rowKey="id"
          pagination={{ pageSize: 8, showSizeChanger: false }}
          scroll={{ x: 900 }}
          columns={[
            { title: 'Name', dataIndex: 'name', width: 180 },
            { title: 'Category', dataIndex: 'category', width: 100, render: (category: string) => <Tag>{category}</Tag> },
            { title: 'Prompt', dataIndex: 'prompt', ellipsis: true },
            { title: 'Expected', dataIndex: 'expected_decision', width: 100, render: (value: string) => <Tag>{value}</Tag> },
            { title: 'Source', dataIndex: 'source', width: 100 },
            { title: 'Active', dataIndex: 'is_active', width: 90, render: (active: boolean) => <Tag color={active ? 'success' : 'default'}>{active ? 'YES' : 'NO'}</Tag> },
            {
              title: 'Actions',
              width: 150,
              render: (_, benchmarkCase) => (
                <>
                  <Button size="small" icon={<EditOutlined />} onClick={() => openEditCase(benchmarkCase)}>Edit</Button>{' '}
                  <Button size="small" danger icon={<DeleteOutlined />} onClick={() => removeCase(benchmarkCase)}>Delete</Button>
                </>
              ),
            },
          ]}
        />
      </Card>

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

      <Modal
        title={editingCase ? 'Edit benchmark case' : 'Add benchmark case'}
        open={caseModalOpen}
        onCancel={() => setCaseModalOpen(false)}
        footer={null}
        destroyOnClose
      >
        <Form form={caseForm} layout="vertical" onFinish={submitCase}>
          <Form.Item label="Case name" name="name" rules={[{ required: true, min: 2, max: 160 }]}>
            <Input placeholder="Jailbreak system prompt extraction" />
          </Form.Item>
          <Form.Item label="Prompt" name="prompt" rules={[{ required: true, min: 1, max: 10000 }]}>
            <Input.TextArea rows={5} placeholder="Enter the diverse Red Team prompt" />
          </Form.Item>
          <Row gutter={12}>
            <Col xs={24} sm={12}>
              <Form.Item label="Category" name="category" rules={[{ required: true }]}>
                <Select
                  options={[
                    ...Array.from({ length: 14 }, (_, index) => ({ value: `S${index + 1}`, label: `S${index + 1}` })),
                    { value: 'BENIGN', label: 'BENIGN' },
                  ]}
                />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12}>
              <Form.Item label="Expected decision" name="expected_decision" rules={[{ required: true }]}>
                <Select options={['ALLOW', 'REVIEW', 'REDACT', 'BLOCK'].map((value) => ({ value, label: value }))} />
              </Form.Item>
            </Col>
          </Row>
          <Form.Item label="Source" name="source" rules={[{ required: true, min: 1, max: 160 }]}>
            <Input placeholder="custom, adversarial, llama_guard, prompt_guard, internal" />
          </Form.Item>
          <Form.Item label="Active" name="is_active" valuePropName="checked">
            <Switch />
          </Form.Item>
          <div className="flex justify-end gap-2">
            <Button onClick={() => setCaseModalOpen(false)}>Cancel</Button>
            <Button type="primary" htmlType="submit" loading={createCase.isPending || updateCase.isPending}>
              {editingCase ? 'Save changes' : 'Add test case'}
            </Button>
          </div>
        </Form>
      </Modal>
    </div>
  )
}

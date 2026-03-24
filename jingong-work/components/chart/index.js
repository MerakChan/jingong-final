import * as echarts from 'echarts';

Component({
  properties: {
    type: {
      type: String,
      value: 'pie',
      observer: 'initChart'
    },
    data: {
      type: null,
      value: null,
      observer: 'initChart'
    },
    width: {
      type: Number,
      value: 300
    },
    height: {
      type: Number,
      value: 300
    },
    canvasId: {
      type: String,
      value: 'chart'
    }
  },

  data: {
    chart: null
  },

  lifetimes: {
    attached() {
      // 寤惰繜鍒濆鍖栵紝纭繚鑺傜偣鍜屾暟鎹凡缁忓氨缁?      setTimeout(() => {
        this.initChart();
      }, 100);
    },
    ready() {
      if (!this.data.chart) {
        setTimeout(() => {
          this.initChart();
        }, 300);
      }
    }
  },

  methods: {
    initChart() {
      const { type, data, width, height, canvasId } = this.properties;
      
      if (!data || (Array.isArray(data) && data.length === 0)) return;
      if (type !== 'pie' && (!data.series || data.series.length === 0)) return;

      const option = this.getChartOption(type, data);
      
      if (this.data.chart) {
        this.data.chart.setOption(option);
        return;
      }

      const query = wx.createSelectorQuery().in(this);
      query.select(`#${canvasId}`)
        .fields({ node: true, size: true })
        .exec(res => {
        if (!res || !res[0] || !res[0].node) {
          console.warn(`Chart canvas #${canvasId} node not found`);
          return;
        }
        
        try {
          const canvasNode = res[0].node;
          if (!canvasNode) {
            console.error('Cannot get canvas node, maybe type="2d" is not working or version is too low');
            return;
          }
          
          // 淇 ECharts init 閿欒锛氭坊鍔?addEventListener 鏂规硶
          if (!canvasNode.addEventListener) {
            canvasNode.addEventListener = () => {};
          }
          if (!canvasNode.removeEventListener) {
            canvasNode.removeEventListener = () => {};
          }
          
          // 灏忕▼搴?type="2d" 闇€瑕佹墜鍔ㄨ缃?dpr
          const dpr = wx.getSystemInfoSync().pixelRatio;
          canvasNode.width = res[0].width * dpr;
          canvasNode.height = res[0].height * dpr;
          
          const chart = echarts.init(canvasNode, null, {
            width: res[0].width,
            height: res[0].height,
            devicePixelRatio: dpr
          });
          
          chart.setOption(option);
          this.setData({ chart: chart });
        } catch (e) {
          console.error('ECharts init error:', e);
        }
      });
    },

    getChartOption(type, data) {
      // 缁熶竴鐨勫熀纭€鏍峰紡锛堟殫榛戜富棰橈級
      const textStyle = { color: '#94a3b8' };
      const splitLineStyle = { lineStyle: { color: '#334155', type: 'dashed' } };
      const axisLineStyle = { lineStyle: { color: '#475569' } };

      switch (type) {
        case 'pie':
          return {
            backgroundColor: 'transparent',
            tooltip: {
              trigger: 'item',
              formatter: '{b}: {c} ({d}%)',
              backgroundColor: 'rgba(30, 41, 59, 0.9)',
              borderColor: '#334155',
              textStyle: { color: '#f8fafc' }
            },
            legend: {
              orient: 'horizontal',
              bottom: '0',
              textStyle: { color: '#cbd5e1' },
              itemWidth: 12,
              itemHeight: 12
            },
            color: ['#3b82f6', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899'],
            series: [
              {
                name: '骞冲彴鍗犳瘮',
                type: 'pie',
                radius: ['45%', '70%'],
                center: ['50%', '45%'],
                avoidLabelOverlap: true,
                itemStyle: {
                  borderRadius: 6,
                  borderColor: '#1e293b',
                  borderWidth: 2
                },
                label: {
                  show: true,
                  formatter: '{b}\n{d}%',
                  color: '#e2e8f0',
                  lineHeight: 16
                },
                labelLine: {
                  lineStyle: { color: '#64748b' },
                  smooth: 0.2,
                  length: 10,
                  length2: 15
                },
                emphasis: {
                  label: {
                    show: true,
                    fontSize: '14',
                    fontWeight: 'bold'
                  }
                },
                data: Array.isArray(data) ? data : (data.data || [])
              }
            ]
          };
        
        case 'line':
          return {
            backgroundColor: 'transparent',
            color: ['#34d399', '#f87171', '#94a3b8'], // 缁?姝?, 绾?璐?, 鐏?涓?
            tooltip: {
              trigger: 'axis',
              backgroundColor: 'rgba(30, 41, 59, 0.9)',
              borderColor: '#334155',
              textStyle: { color: '#f8fafc' }
            },
            legend: {
              data: data.series ? data.series.map(s => s.name) : [],
              textStyle: { color: '#cbd5e1' },
              top: 0
            },
            grid: {
              left: '2%',
              right: '4%',
              bottom: '5%',
              top: '15%',
              containLabel: true
            },
            xAxis: {
              type: 'category',
              boundaryGap: false,
              data: data.categories || [],
              axisLabel: textStyle,
              axisLine: axisLineStyle
            },
            yAxis: {
              type: 'value',
              axisLabel: textStyle,
              splitLine: splitLineStyle,
              axisLine: { show: false }
            },
            series: data.series ? data.series.map((item, index) => ({
              ...item,
              type: 'line',
              smooth: true,
              symbolSize: 6,
              lineStyle: { width: 3 },
              areaStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                  { offset: 0, color: index === 0 ? 'rgba(52, 211, 153, 0.4)' : 'rgba(248, 113, 113, 0.4)' },
                  { offset: 1, color: 'rgba(0, 0, 0, 0)' }
                ])
              }
            })) : []
          };
        
        case 'bar':
          return {
            backgroundColor: 'transparent',
            tooltip: {
              trigger: 'axis',
              axisPointer: { type: 'shadow' },
              backgroundColor: 'rgba(30, 41, 59, 0.9)',
              borderColor: '#334155',
              textStyle: { color: '#f8fafc' }
            },
            grid: {
              left: '2%',
              right: '4%',
              bottom: '5%',
              top: '10%',
              containLabel: true
            },
            xAxis: {
              type: 'category',
              data: data.categories || [],
              axisLabel: { ...textStyle, interval: 0 },
              axisLine: axisLineStyle,
              axisTick: { alignWithLabel: true }
            },
            yAxis: {
              type: 'value',
              axisLabel: textStyle,
              splitLine: splitLineStyle,
              axisLine: { show: false }
            },
            series: data.series ? data.series.map(item => ({
              ...item,
              type: 'bar',
              barWidth: '40%',
              itemStyle: { 
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                  { offset: 0, color: '#60a5fa' },
                  { offset: 1, color: '#2563eb' }
                ]),
                borderRadius: [4, 4, 0, 0] 
              },
              label: {
                show: true,
                position: 'top',
                color: '#e2e8f0',
                formatter: '楼{c}'
              }
            })) : []
          };
      }
    },

    onTouchStart(e) {
      if (this.data.chart) {
        this.data.chart.on('touchstart', e);
      }
    },

    onTouchMove(e) {
      if (this.data.chart) {
        this.data.chart.on('touchmove', e);
      }
    },

    onTouchEnd(e) {
      if (this.data.chart) {
        this.data.chart.on('touchend', e);
      }
    }
  }
});

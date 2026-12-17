#include <chrono>
#include <iostream>

#include "behaviortree_cpp/bt_factory.h"

// 同期アクション: 1 回の tick で終わる処理
class SaySomething : public BT::SyncActionNode
{
public:
  SaySomething(const std::string& name, const BT::NodeConfig& config)
    : BT::SyncActionNode(name, config)
  {}

  static BT::PortsList providedPorts()
  {
    return { BT::InputPort<std::string>("message", "話す内容") };
  }

  BT::NodeStatus tick() override
  {
    auto msg = getInput<std::string>("message");
    if(!msg)
    {
      throw BT::RuntimeError("missing port [message]: ", msg.error());
    }
    std::cout << "Robot says: " << msg.value() << std::endl;
    return BT::NodeStatus::SUCCESS;
  }
};

// 非同期アクション: 何回かの tick にまたがる処理
class GoTo : public BT::StatefulActionNode
{
public:
  GoTo(const std::string& name, const BT::NodeConfig& config)
    : BT::StatefulActionNode(name, config)
  {}

  static BT::PortsList providedPorts()
  {
    return { BT::InputPort<std::string>("goal", "移動先") };
  }

  // IDLE から始まるときに 1 回だけ呼ばれる
  BT::NodeStatus onStart() override
  {
    auto goal = getInput<std::string>("goal");
    if(!goal)
    {
      throw BT::RuntimeError("missing port [goal]: ", goal.error());
    }
    std::cout << "移動開始: " << goal.value() << std::endl;
    finish_time_ = std::chrono::steady_clock::now() + std::chrono::milliseconds(200);
    return BT::NodeStatus::RUNNING;
  }

  // RUNNING の間、tick のたびに呼ばれる。ここで待ってはいけない
  BT::NodeStatus onRunning() override
  {
    if(std::chrono::steady_clock::now() < finish_time_)
    {
      return BT::NodeStatus::RUNNING;
    }
    std::cout << "到着" << std::endl;
    return BT::NodeStatus::SUCCESS;
  }

  // RUNNING の間に中断されたときに呼ばれる
  void onHalted() override
  {
    std::cout << "移動を中断" << std::endl;
  }

private:
  std::chrono::steady_clock::time_point finish_time_;
};

static const char* xml_text = R"(
<root BTCPP_format="4">
  <BehaviorTree ID="MainTree">
    <ReactiveSequence>
      <IsBatteryOK/>
      <Sequence>
        <SaySomething message="出発します"/>
        <GoTo goal="{target}"/>
        <SaySomething message="着きました"/>
      </Sequence>
    </ReactiveSequence>
  </BehaviorTree>
</root>
)";

int main()
{
  BT::BehaviorTreeFactory factory;

  // ノードを登録する。ID は XML のタグ名になる
  factory.registerNodeType<SaySomething>("SaySomething");
  factory.registerNodeType<GoTo>("GoTo");
  factory.registerSimpleCondition("IsBatteryOK",
                                  [](BT::TreeNode&) { return BT::NodeStatus::SUCCESS; });

  // Blackboard に初期値を入れてツリーを作る
  auto blackboard = BT::Blackboard::create();
  blackboard->set("target", std::string("台所"));

  factory.registerBehaviorTreeFromText(xml_text);
  auto tree = factory.createTree("MainTree", blackboard);

  // 完了するまで tick する
  BT::NodeStatus status = tree.tickWhileRunning();
  std::cout << "結果: " << BT::toStr(status) << std::endl;
  return 0;
}

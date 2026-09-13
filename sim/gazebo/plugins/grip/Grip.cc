// A commanded ideal vacuum constraint. No suction seal or friction is simulated.
#include <atomic>
#include <string>
#include <gz/plugin/Register.hh>
#include <gz/transport/Node.hh>
#include <gz/msgs/empty.pb.h>
#include <gz/msgs/stringmsg.pb.h>
#include <gz/sim/System.hh>
#include <gz/sim/Model.hh>
#include <gz/sim/components/DetachableJoint.hh>
#include <gz/sim/components/Model.hh>
#include <gz/sim/components/Name.hh>
#include <gz/sim/components/Link.hh>
#include <gz/sim/components/ParentEntity.hh>

namespace amhs {
class Grip : public gz::sim::System,
             public gz::sim::ISystemConfigure,
             public gz::sim::ISystemPreUpdate {
  gz::transport::Node node;
  gz::transport::Node::Publisher status;
  gz::sim::Entity parent{gz::sim::kNullEntity}, joint{gz::sim::kNullEntity};
  std::string childModel, childLink;
  std::atomic<int> command{0};
  unsigned ticks{0};
public:
  void Configure(const gz::sim::Entity &entity,
      const std::shared_ptr<const sdf::Element> &sdf,
      gz::sim::EntityComponentManager &ecm,
      gz::sim::EventManager &) override {
    parent=gz::sim::Model(entity).LinkByName(ecm,sdf->Get<std::string>("parent_link"));
    childModel=sdf->Get<std::string>("child_model");
    childLink=sdf->Get<std::string>("child_link");
    const auto topic=sdf->Get<std::string>("topic");
    node.Subscribe(topic+"/attach",&Grip::Attach,this);
    node.Subscribe(topic+"/detach",&Grip::Detach,this);
    status=node.Advertise<gz::msgs::StringMsg>(topic+"/state");
  }
  void Attach(const gz::msgs::Empty &) {command=1;}
  void Detach(const gz::msgs::Empty &) {command=-1;}
  void PreUpdate(const gz::sim::UpdateInfo &info,
                 gz::sim::EntityComponentManager &ecm) override {
    if(info.paused) return;
    int requested=command.exchange(0);
    if(requested==-1 && joint!=gz::sim::kNullEntity) {
      ecm.RequestRemoveEntity(joint); joint=gz::sim::kNullEntity;
    }
    if(requested==1 && joint==gz::sim::kNullEntity && parent!=gz::sim::kNullEntity) {
      auto model=ecm.EntityByComponents(gz::sim::components::Model(),
                                      gz::sim::components::Name(childModel));
      auto child=ecm.EntityByComponents(gz::sim::components::Link(),
          gz::sim::components::ParentEntity(model),gz::sim::components::Name(childLink));
      if(child!=gz::sim::kNullEntity) {
        joint=ecm.CreateEntity();
        ecm.CreateComponent(joint,gz::sim::components::DetachableJoint({parent,child,"fixed"}));
      }
    }
    if(++ticks%50==0 || requested!=0) {
      gz::msgs::StringMsg message;
      message.set_data(joint==gz::sim::kNullEntity ? "detached" : "attached");
      status.Publish(message);
    }
  }
};
}
GZ_ADD_PLUGIN(amhs::Grip,gz::sim::System,
              amhs::Grip::ISystemConfigure,amhs::Grip::ISystemPreUpdate)
